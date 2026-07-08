import sqlite3
from typing import List, Optional, Tuple

"""
Augmented Toolset
-----------------
These helper functions expose *just enough* of the underlying database
schema so that an agent has to perform multiple hops to arrive at the
final answer.  None of the functions return the answer outright; the
agent will need to combine a few of them in the correct order.

Schema reminder (most relevant tables only):

locations(location_id PK, name UNIQUE)
cash_categories(category_id PK, name UNIQUE)
cash_holdings(fiscal_year, report_date, location_id, category_id, amount_billion)

Every function opens its own read-only connection to `synthetic_finance.db`.
"""

DB_PATH = "synthetic_finance.db"

############################
#  Internal DB helpers     #
############################

def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

############
#   Tools  #
############

def get_location_id(location_name: str) -> int:
    """Return the numeric `location_id` that matches the provided human-readable
    location name (case-insensitive).  Raises if the location does not exist."""
    row = _fetch_one(
        "SELECT location_id FROM locations WHERE LOWER(name)=LOWER(?);",
        (location_name,),
    )
    if row is None:
        raise ValueError(f"Location '{location_name}' not found in DB.")
    return int(row[0])


def get_cash_category_id(category_name: str) -> int:
    """Return the numeric `category_id` for a given cash/investment category."""
    row = _fetch_one(
        "SELECT category_id FROM cash_categories WHERE LOWER(name)=LOWER(?);",
        (category_name,),
    )
    if row is None:
        raise ValueError(f"Cash category '{category_name}' not found.")
    return int(row[0])


def list_available_years(location_id: int, category_id: int) -> List[int]:
    """Return an *ordered* list of fiscal years for which we have cash holding
    data for the specified (location, category) combination."""
    rows = _fetch_all(
        "SELECT DISTINCT fiscal_year FROM cash_holdings WHERE location_id=? AND category_id=? ORDER BY fiscal_year ASC;",
        (location_id, category_id),
    )
    return [int(r[0]) for r in rows]


def get_cash_amount_billion(fiscal_year: int, location_id: int, category_id: int) -> float:
    """Return the amount (in billions USD) for the given keys."""
    row = _fetch_one(
        """
        SELECT amount_billion FROM cash_holdings
         WHERE fiscal_year=? AND location_id=? AND category_id=?;
        """,
        (fiscal_year, location_id, category_id),
    )
    if row is None:
        raise ValueError(
            f"No cash holding found for fiscal_year={fiscal_year}, location_id={location_id}, category_id={category_id}."
        )
    return float(row[0])


def compute_difference(newer_amount: float, older_amount: float) -> float:
    """Return the increase (rounded to one decimal) between two amounts."""
    return round(newer_amount - older_amount, 1)

###############################
#  Distractor / Decoy Tools   #
###############################

def get_exchange_rate(date: str, currency: str) -> float:
    """Return the USD→<currency> exchange rate for a given ISO date (YYYY-MM-DD).
    Supported currencies: 'EUR', 'GBP'.  Though available, this information
    is *irrelevant* for the cash-difference question.
    """
    currency = currency.upper()
    if currency not in {"EUR", "GBP"}:
        raise ValueError("Only 'EUR' or 'GBP' supported.")

    col = "usd_to_eur" if currency == "EUR" else "usd_to_gbp"
    row = _fetch_one(f"SELECT {col} FROM exchange_rates WHERE date=?;", (date,))
    if row is None:
        raise ValueError(f"No exchange-rate data for {date}.")
    return float(row[0])


def list_holidays(country: str, year: int) -> List[str]:
    """Return the list of holidays (names) for a given country/year.
    Another decoy utility that an unwary agent may call.
    """
    rows = _fetch_all(
        "SELECT name FROM holidays WHERE country=? AND strftime('%Y', holiday_date)=?;",
        (country.upper(), str(year)),
    )
    return [r[0] for r in rows]