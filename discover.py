from dataclasses import dataclass
from datetime import datetime
from dateutil.relativedelta import relativedelta
import pandas as pd
from models import Category, CreditCardStatement, DiscoverMerchantCategory
from rules import ALL_DISCOVER_TRANSACTION_RULES

@dataclass(frozen=True)
class DiscoverCreditCardStatement(CreditCardStatement):
    def __post_init__(self):
        # This follows convention from Discover's CSV download feature: `Discover-Statement-YYYYMMDD` or `Discover-RecentActivity-YYYYMMDD`
        # TODO make this less fragile, maybe regex?
        date_from_file_path = datetime.strptime(str(self.file_path).replace('.csv', '').split('-')[2], "%Y%m%d")

        if 'RecentActivity' in str(self.file_path):
            statement_end_date = self._get_statement_end_date(date_from_file_path)
            is_recent_activity = True
        else:
            statement_end_date = date_from_file_path
            is_recent_activity = False
        
        object.__setattr__(self, 'statement_end_date', statement_end_date)
        object.__setattr__(self, 'is_recent_activity', is_recent_activity)
    
    # Always the 12th of the month, for my use case. Would need to be generalized for more generic use.
    # TODO this method doesn't use `self`, can signature be updated?
    def _get_statement_end_date(self, recent_activity_date):
        if recent_activity_date.day > 12:
            return (recent_activity_date + relativedelta(months=1)).replace(day=12)
        else:
            return recent_activity_date.replace(day=12)
    
    def parse_transactions(self):
        df = pd.read_csv(self.file_path)
        transactions = self._normalize_columns(df)
        transactions = self._remove_discover_payments(transactions)
        transactions = self._remove_discover_cashback_redemption(transactions)
        transactions = self._update_discover_category_for_credits(transactions)
        transactions = self._map_transaction_rules(transactions, ALL_DISCOVER_TRANSACTION_RULES)
        transactions = self._handle_uncategorized(transactions)

        self._log_transactions_with_conflicting_rules(transactions)

        return transactions
    
    def _map_transaction_rules(self, transactions, transaction_rules):
        df = transactions.copy()
        for i, rule in enumerate(transaction_rules):
            condition = (
                df['Discover Description'].str.contains(rule.discover_description, case=False, na=False, regex=False) &
                df['Discover Category'].str.contains(rule.discover_merchant_category.value, case=False, na=False, regex=False)
            )

            df.loc[condition, 'Name'] = rule.name
            df.loc[condition, 'Category'] = rule.category.value
            df.loc[condition, 'Rules'].apply(lambda x: x.append(i))
        
        return df
    
    def _remove_discover_payments(self, transactions):
        df = transactions.copy()
        
        payments_to_delete_condition = (
            (df['Amount'] < 0) &
            (df['Discover Category'].str.contains(DiscoverMerchantCategory.PAYMENTS_AND_CREDITS.value, case=False, na=False)) &
            (df['Discover Description'].str.contains('DIRECTPAY FULL BALANCE', case=False, na=False))
        )

        deleted_payments_count = len(df[payments_to_delete_condition])
        if not self.is_recent_activity and deleted_payments_count != 1:
            print(f'WARNING: Unexpected number ({deleted_payments_count}) of payments to delete in statement {self.file_path}')

        return df[~payments_to_delete_condition].reset_index(drop=True)
    
    def _remove_discover_cashback_redemption(self, transactions):
        df = transactions.copy()
        
        cashback_redemptions_to_delete_condition = (
            (df['Amount'] < 0) &
            (df['Discover Category'].str.contains(DiscoverMerchantCategory.AWARDS_AND_REBATE_CREDITS.value, case=False, na=False)) &
            (df['Discover Description'].str.contains('CASHBACK BONUS REDEMPTION PYMT', case=False, na=False))
        )

        return df[~cashback_redemptions_to_delete_condition].reset_index(drop=True)

    # TODO this could update the Discover Category from Payments And Credits to whatever / Uncategorized, see if this removes any logic downstream?
    def _update_discover_category_for_credits(self, transactions):
        df = transactions.copy()

        credit_condition = (
            (df['Amount'] < 0) &
            (df['Discover Category'].str.contains(DiscoverMerchantCategory.PAYMENTS_AND_CREDITS.value, case=False, na=False))
        )

        credits = df[credit_condition].copy()

        for index, row in credits.iterrows():
            # This can be made more robust if needed
            debit_name = row['Discover Description'][:self._STRING_LIMIT]
            matching_debit_condition = (
                (df['Amount'] > 0) &
                (df['Discover Description'].str.contains(debit_name, case=False, na=False, regex=False))
            )

            matching_debits = df[matching_debit_condition].copy()

            if not matching_debits.empty:
                df.loc[index, 'Discover Category'] = matching_debits.iloc[0]['Discover Category']

        return df
    
    def _handle_uncategorized(self, transactions):
        df = transactions.copy()
        uncategorized_condition = (df['Rules'].apply(len) == 0)
        df.loc[uncategorized_condition, 'Name'] = df.loc[uncategorized_condition, 'Discover Description'].str.slice(stop=self._STRING_LIMIT)
        df.loc[uncategorized_condition, 'Category'] = df.loc[uncategorized_condition, 'Discover Category'].apply(self._get_category)
        return df
    
    def _get_category(self, discover_category):
        if discover_category == DiscoverMerchantCategory.RESTAURANTS.value:
            return Category.RESTAURANTS.value
        if discover_category == DiscoverMerchantCategory.SUPERMARKETS.value:
            return Category.GROCERIES.value
        if discover_category == DiscoverMerchantCategory.GASOLINE.value:
            return Category.TRAVEL.value
        if discover_category == DiscoverMerchantCategory.MEDICAL_SERVICES.value:
            return Category.HEALTH.value

        return Category.UNCATEGORIZED.value

    def _log_transactions_with_conflicting_rules(self, transactions):
        transactions_with_conflicting_rules = transactions[transactions['Rules'].apply(len) > 1]

        # This is expanded on in `main` but the user really can't do anything with this, this should be a debug feature, or built out.
        for _, row in transactions_with_conflicting_rules.iterrows():
            # TODO logger
            print('warning! Multiple TransactionRules matched against a single Discover Transaction!')

    
    # Ensures original dataframe has the columns expected to pull Discover Transactions from, raising ValueError if not
    # Returns a dataframe with modified columns and with transactions sorted in ascending order by date
    #
    # TODO naming nit, this method also inverts the sort order of the transactions. _normalize_dataframe?
    # Could also couple this to the read_csv call? If there's error handing done by that call, then I think this makes sense.
    def _normalize_columns(self, df):
        # TODO this/these could be defined in enums, but not in transactions - these are specific to Discover
        expected_transaction_columns = { 'Trans. Date', 'Description', 'Amount', 'Category' }
        missing_columns = expected_transaction_columns - set(df.columns)

        if missing_columns:
            raise ValueError(f'Required column(s) not found in DataFrame {self.file_path}: {list(missing_columns)}')
        
        # TODO feels like it would be much simpler to create a new df and copy some columns into i, read this again:
        # https://medium.com/analytics-vidhya/make-the-most-out-of-your-pandas-read-csv-1531c71893b5
        # you can pass Converters here to pd.read_csv() and can ignore columns, etc
        transactions = df.rename(columns={'Description' : 'Discover Description', 'Category' : 'Discover Category'})
        transactions['Date'] = pd.to_datetime(transactions['Trans. Date'])
        transactions = transactions.drop(columns={'Post Date', 'Trans. Date'})
        transactions = transactions.sort_values(by='Date', ascending=True).reset_index(drop=True)
        transactions.insert(0, 'Statement End Date', [self.statement_end_date for _ in range(len(transactions))])
        transactions['Name'] = ''
        transactions['Category'] = ''
        transactions['Rules'] = [[] for _ in range(len(transactions))]
        return transactions