import abc
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

class Category(Enum):
    RESTAURANTS =       ('Restaurants',     '#fbb954')
    COFFEE_SHOPS =      ('Coffee Shops',    '#cd683d')
    GROCERIES =         ('Groceries',       '#905ea9')
    SUBSCRIPTIONS =     ('Subscriptions',   '#ae2334')
    UBER_EATS =         ('Uber Eats',       '#1ebc73')
    PHOTOGRAPHY =       ('Photography',     '#4d65b4')
    UTILITIES =         ('Utilities',       '#f79617')
    INSURANCE =         ('Insurance',       '#fdcbb0')
    HOUSEHOLD =         ('Household',       '#c7dcd0')
    CLOTHING =          ('Clothing',        '#547e64')
    HAIRCUT =           ('Haircut',         '#ab947a')
    TRAVEL =            ('Travel',          '#8fd3ff')
    AMAZON =            ('Amazon',          '#4d9be6')
    HEALTH =            ('Health',          '#e83b3b')
    UNCATEGORIZED =     ('Uncategorized',   '#625565')

    # `color` is used for graphs and plots
    # https://matplotlib.org/stable/gallery/color/named_colors.html
    # https://lospec.com/palette-list/resurrect-64
    def __new__(cls, value, color='black'):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.color = color  
        return obj

# This is unreferenced, since we do everything inside the pandas dataframe
# We'll need to know what the target Transaction definition is, but maybe there's a way to define a schema in pandas?
# NOTE looks like pandera is the library for this, where we can define typed columns and have schema checks when we append! :)
# TODO would need to check if there is a schema check that allows for additional columns - like `Discover Description`, or if we would just need
# to standardize that to `Original Description` and maybe even add a field for that encodes `Discover` vs `Chase` on the transaction itself? hmmm
@dataclass(frozen=True)
class Transaction:
    name: str
    category: Category
    date: datetime
    amount: float
    statement_end_date: datetime # used for plotting

# TODO does this need to be here or can i move it into the discover class?
class DiscoverMerchantCategory(Enum):
    RESTAURANTS =               'Restaurants'
    SUPERMARKETS =              'Supermarkets'
    MERCHANDISE =               'Merchandise'
    SERVICES =                  'Services'
    TRAVEL_AND_ENTERTAINMENT =  'Travel/ Entertainment'
    MEDICAL_SERVICES =          'Medical Services'
    GASOLINE =                  'Gasoline'
    EDUCATION =                 'Education'
    PAYMENTS_AND_CREDITS =      'Payments and Credits'
    AWARDS_AND_REBATE_CREDITS = 'Awards and Rebate Credits'

# NOTE: `ABC` is only being added because Chase support is in progress (as opposed to Discover)
@dataclass(frozen=True)
class CreditCardStatement(abc.ABC):
    file_path: str
    statement_end_date: datetime = field(init=False)
    is_recent_activity: bool = field(init=False)
    # TODO this default could be a constant somewhere, or defined in the plots class?
    _STRING_LIMIT: int = field(init=False, hash=False, compare=False, repr=False, default=10)

    @abc.abstractmethod
    def parse_transactions():
        pass