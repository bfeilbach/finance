from dateutil.relativedelta import relativedelta
from pandas import concat, date_range, DataFrame
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import re
from models import Category
from discover import DiscoverCreditCardStatement
from plots import bar, bar2, barh, stacked_bar

# NOTE: a topic that keeps reappearing is the fact that I'm not using TimeIndexed dataframes.
# This means that uploading Jan, Feb, Apr, there will be no indication of Mar accidentally being excluded.
# Not sure if I'll be able to use the TimeIndexed shorthands for all cases ("M", "MS", (end of month and start of month series)), 
# I will need to manage the statement ranges still.

class TransactionManager:
    def __init__(self):
        self._transactions = DataFrame() # Ideally this would enforce a schema, see comments above
        self._statements = set() # TODO i sort this all the time, this should be a sorted list, there is a package for this
        self._has_recent_activity = False # TODO this will need to change to a dictionary `{'Discover': true, 'Chase': false}` later.
        self._category_color_map = { c.value: c.color for c in Category }
        self._priority_categories = [ Category.GROCERIES.value, Category.RESTAURANTS.value, Category.UBER_EATS.value, Category.COFFEE_SHOPS.value ]
    
    def parse_transactions(self, file_path):
        # NOTE main ensures CSV, Discover ensures schema, this class ensures compatibility with other statements.

        statement = DiscoverCreditCardStatement(file_path)
        self._validate_statement_compatibility(statement)
        transactions = statement.parse_transactions()

        self._statements.add(statement)
        self._transactions = concat([self._transactions, transactions], ignore_index=True) # TODO ensure schema is maintained?
        self._has_recent_activity |= statement.is_recent_activity
    
    def _validate_statement_compatibility(self, statement):
        if statement in self._statements:
            raise ValueError(f'Transactions have already been parsed for {statement}')

        if self._statements:
            latest_statement_end_date = max([s.statement_end_date for s in self._statements])
            statement_end_date = statement.statement_end_date

            if self._has_recent_activity and statement.is_recent_activity:
                raise ValueError(f'Recent Activity has already been parsed')
            elif self._has_recent_activity and not statement.is_recent_activity and statement_end_date >= latest_statement_end_date:
                raise ValueError(f'TODO')
            elif not self._has_recent_activity and statement.is_recent_activity and statement_end_date <= latest_statement_end_date:
                raise ValueError(f'TODO') # TODO having a hard time wording this - it could also be a custom exception: InvalidRecentActivityError?

    def _get_output_directory(self):
        # TODO account for Chase or Discover+Chase
        latest_statement_end_date = max([s.statement_end_date for s in self._statements])
        base_dir_name = f'Discover-Report-{latest_statement_end_date.strftime('%Y%m%d')}'
        initial_path = Path(base_dir_name) # TODO this implicitly uses Path('.'), which is explicitly used below. Could be standardized

        if not initial_path.exists():
            return initial_path
    
        # Append `(n)` to make the output directory unique
        pattern = re.compile(f"^{re.escape(str(initial_path))} \\((\\d+)\\)$")
        
        # Initializing with `0` accounts for when the `initial_path` exists and no matches are found below
        n = [0] 
        for item in Path('.').iterdir():
            match = pattern.fullmatch(item.name)
            if match:
                n.append(int(match.group(1)))
        
        return Path(f'{base_dir_name} ({max(n) + 1})')

    def create_report(self, transaction_output_filename='complete.txt'):
        # TODO this call fails when there are no statements! :)
        earliest_start_date, latest_end_date = self._get_report_dates()

        output_directory = self._get_output_directory()

        # TODO put this behind a flag and use `output_directory` as part of the `transaction_output_filename`?
        self._append_dataframe_to_file(self._transactions, transaction_output_filename)

        categorized_spend = self._get_categorized_spend()

        # TODO error handling for when there are less than 4 of these in a multi-statement report, less of a worry since removing it from this class's interface
        # Also, could plot the net statement spend if less than 4 are provided.
        priority_categories = self._priority_categories if self._priority_categories else list(self._transactions['Category'].value_counts().head(3))

        fig = plt.figure(figsize=(16, 9))
        fig.canvas.manager.set_window_title(str(output_directory))
        fig.suptitle(f'Discover Credit Card ({earliest_start_date.strftime('%b %Y')} - {latest_end_date.strftime('%b %Y')}{' [Recent Activity]' if self._has_recent_activity else ''})\nTotal Spend: ${categorized_spend['Amount'].sum():,.2f}', fontsize=12, fontweight='bold')
        gs = gridspec.GridSpec(2, 4, figure=fig)

        ax_bar = fig.add_subplot(gs[0, :3])
        ax_bar = bar(categorized_spend, ax_bar, 'Categorized Spend', 'Category', 'Amount', self._get_colors(categorized_spend['Category']))

        large_transactions = self._get_large_transactions()
        ax_large_transactions = fig.add_subplot(gs[0, 3])
        ax_large_transactions = barh(large_transactions, ax_large_transactions, 'Large Transactions', 'Name', 'Amount', self._get_colors(large_transactions['Category']))

        # NOTE passing a years worth of statements may break the formatting
        # TODO it would be awesome to set a maximum bar width (also for barh), to make recent activity look more appealing / more standard to other reports

        if self._is_multi_statement():
            # TODO lmao loop over this
            ax_priority_0 = fig.add_subplot(gs[1, 0])
            df_0 = self._transactions[self._transactions['Category'] == priority_categories[0]]
            # TODO regarding the note below, I think the reindexing will fix this, and I can now add a formatted label... I think I can even get rid of bar2 at this point! combining them
            # TODO we'll need at least one more change to get the call to bar to work here. The shape of categorized_spend is (16,2) and the shape of df_0 is (7,) so I think
            # thats the difference. Note that this is indeed a df now instead of a series tho. Maybe reset_index? drop=True? unsure
            df_0 = df_0.groupby('Statement End Date')['Amount'].sum().reindex(sorted([s.statement_end_date for s in self._statements])) # NOTE: this returns a Series instead of a DataFrame, and that's why things deviate
            df_0 = df_0.fillna(0.0)
            ax_priority_0 = bar2(df_0, ax_priority_0, priority_categories[0], self._get_colors([priority_categories[0]]), hatch_last_column=self._has_recent_activity)

            ax_priority_1 = fig.add_subplot(gs[1, 1])
            df_1 = self._transactions[self._transactions['Category'] == priority_categories[1]]
            df_1 = df_1.groupby('Statement End Date')['Amount'].sum().reindex(sorted([s.statement_end_date for s in self._statements])) # NOTE: this returns a Series instead of a DataFrame, and that's why things deviate
            df_1 = df_1.fillna(0.0)
            ax_priority_1 = bar2(df_1, ax_priority_1, priority_categories[1], self._get_colors([priority_categories[1]]), hatch_last_column=self._has_recent_activity)

            ax_priority_2 = fig.add_subplot(gs[1, 2])
            df_2 = self._transactions[self._transactions['Category'] == priority_categories[2]]
            df_2 = df_2.groupby('Statement End Date')['Amount'].sum().reindex(sorted([s.statement_end_date for s in self._statements])) # NOTE: this returns a Series instead of a DataFrame, and that's why things deviate
            df_2 = df_2.fillna(0.0)
            ax_priority_2 = bar2(df_2, ax_priority_2, priority_categories[2], self._get_colors([priority_categories[2]]), hatch_last_column=self._has_recent_activity)

            ax_priority_3 = fig.add_subplot(gs[1, 3])
            df_3 = self._transactions[self._transactions['Category'] == priority_categories[3]]
            df_3 = df_3.groupby('Statement End Date')['Amount'].sum().reindex(sorted([s.statement_end_date for s in self._statements])) # NOTE: this returns a Series instead of a DataFrame, and that's why things deviate
            df_3 = df_3.fillna(0.0)
            ax_priority_3 = bar2(df_3, ax_priority_3, priority_categories[3], self._get_colors([priority_categories[3]]), hatch_last_column=self._has_recent_activity)
        else:
            daily_priority_category_amounts = self._get_daily_prioritized_spend(priority_categories, earliest_start_date, latest_end_date)
            # TODO rename this as well - what even really is this? it can be simplified - but also watch for user input sanitization? that should happen above
            category_cols_for_plot = [col for col in daily_priority_category_amounts.columns if col in self._category_color_map]
            ax_daily_stacked = fig.add_subplot(gs[1, :]) # entire bottom row
            ax_daily_stacked = stacked_bar(daily_priority_category_amounts, category_cols_for_plot, ax_daily_stacked, 'Priority Categorized Spend', [self._category_color_map[category] for category in category_cols_for_plot], hatch=self._has_recent_activity)

        plt.tight_layout(rect=[0, 0, 1, .98])
        plt.show()
    
    # TODO make sure this isn't coupled to the Discover impl, once Chase is added.
    def _get_report_dates(self):
        sorted_statement_end_dates = sorted([s.statement_end_date for s in self._statements])
        # TODO is this coupled to Discover impl?
        earliest_start_date = sorted_statement_end_dates[0] - relativedelta(months=1)
        # TODO probably should document this - its used for plot range, but not to be used for matching the input file names
        latest_end_date = sorted_statement_end_dates[-1] - relativedelta(days=1)
        return earliest_start_date, latest_end_date
    
    def _get_categorized_spend(self):
        return self._transactions.groupby('Category')['Amount'].sum().reset_index() # TODO revisit this and see what reset_index() does here? it breaks if removed
    
    def _get_large_transactions(self):
        # TODO does this return a series instead of a dataframe, and that just works with barh? would a reset index help here?
        return self._transactions[self._transactions['Amount'] >= 100.00].nlargest(20, 'Amount').iloc[::-1]
    
    def _get_daily_prioritized_spend(self, priority_categories, min_date, max_date): # TODO do we want this 2nd param or should it come from self?
        # NOTE We want to be careful here - it could truncate/obfuscate transactions or add empty/extra dates to the beginning/end of the statement range if this is wrong
        # NOTE The goal here is to present all of the transactions from this statement, along with days with 0 spend, without any "extra" empty days being included in the range
        # This aligns with the known topic of not using a Time-based Index in all cases. Use the `Statement End Date` column as the source of truth of what Statement a transaction came from
        full_date_range = date_range(start=min_date, end=max_date, freq='D')
        priority_transactions = self._transactions[self._transactions['Category'].isin(priority_categories)].copy() # TODO why copy here?
        return priority_transactions.groupby([priority_transactions['Date'], 'Category'])['Amount'].sum().unstack(fill_value=0).reindex(full_date_range)
    
    def _get_colors(self, categories):
        return [self._category_color_map[category] for category in categories]
    
    def _is_multi_statement(self):
        return len(self._statements) > 1
    
    def _append_dataframe_to_file(self, dataframe, output_filename="dataframe_output.txt"):
        with open(output_filename, 'a', encoding='utf-8') as f:
            if dataframe.empty:
                f.write(f"--- (Empty) ---\n\n")
            else:
                f.write(dataframe.to_string() + "\n")