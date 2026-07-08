import sqlite3
from typing import List, Union

# Path to the augmented SQLite database (will be overwritten by the generator)
DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers
###############################################################################

def _fetchall(query: str, params: tuple = (), db_path: str = DB_PATH):
    """Utility: fetch all rows for a query and immediately close connection."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: tuple = (), db_path: str = DB_PATH):
    """Utility: fetch single row (first column) for a query and immediately close."""
    rows = _fetchall(query, params, db_path)
    if not rows:
        raise ValueError("Query returned no rows for params %s" % (params,))
    return rows[0][0]

###############################################################################
# Core tools that can be chained to answer the target question
###############################################################################

def list_available_categories(year: int, db_path: str = DB_PATH) -> List[str]:
    """
    Return a list of premium categories available for the given year.
    Typical categories: "direct", "ceded", "assumed", "net".
    """
    rows = _fetchall(
        "SELECT DISTINCT category FROM premiums_by_category WHERE year = ?",
        (year,), db_path,
    )
    return [r[0] for r in rows]


def get_amount_for_year_category(year: int, category: str, db_path: str = DB_PATH) -> float:
    """
    Retrieve the annual amount (in millions USD) for the specified year & category.

    Example:
        get_amount_for_year_category(2008, "direct") -> 16087.0
    """
    return float(
        _fetchone(
            "SELECT amount FROM premiums_by_category WHERE year = ? AND category = ?",
            (year, category.lower()),
            db_path,
        )
    )


def compute_ratio(numerator: Union[int, float], denominator: Union[int, float], precision: int = 2) -> float:
    """
    Compute `numerator / denominator` rounded to the desired precision.
    Guards against division by zero.
    """
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero while computing ratio.")
    return round(float(numerator) / float(denominator), precision)

###############################################################################
# Supplementary / potentially distracting tools
###############################################################################

def get_quarterly_sum(year: int, category: str, db_path: str = DB_PATH) -> float:
    """
    Return the sum of the 4 quarterly rows for the given year & category.
    (Should match the annual amount but involves aggregation.)
    """
    value = _fetchone(
        "SELECT SUM(amount) FROM quarterly_premiums WHERE year = ? AND category = ?",
        (year, category.lower()),
        db_path,
    )
    return float(value)


def get_percentage_assumed_to_net(year: int, db_path: str = DB_PATH) -> str:
    """
    Fetch the stored percentage of assumed premiums to net premiums for a year.
    Not needed for the target ratio but may look attractive.
    """
    return _fetchone(
        "SELECT percentage FROM assumed_net_percentages WHERE year = ?",
        (year,),
        db_path,
    )


def list_companies_by_domicile(domicile: str, db_path: str = DB_PATH) -> List[str]:
    """
    Return names of companies registered in the specified domicile.
    Entirely irrelevant for the current task – acts as a decoy.
    """
    rows = _fetchall(
        "SELECT company_name FROM companies WHERE domicile = ?",
        (domicile,),
        db_path,
    )
    return [r[0] for r in rows]

###############################################################################
# Exports
###############################################################################
__all__ = [
    "list_available_categories",
    "get_amount_for_year_category",
    "compute_ratio",
    "get_quarterly_sum",
    "get_percentage_assumed_to_net",
    "list_companies_by_domicile",
]