import sqlite3
from functools import lru_cache
from typing import List, Union

"""
A richer toolset that reflects the more normalized database built by
`synthetic_db_generator_augmented.py`.
The agent is forced to walk through several indirections (names ➜ dimension IDs ➜
fact table) before it can fetch the numeric values that matter.  Additional
utility helpers split the arithmetic and formatting so that the final answer
is only reachable in multiple hops.
"""

###############################################################################
# Constants & internal helpers (NOT exposed to the agent)                    #
###############################################################################

DB_PATH = "synthetic_finance.db"  # default file name used by the DB generator


@lru_cache(maxsize=None)
def _get_conn() -> sqlite3.Connection:
    """Return a cached sqlite connection to the synthetic finance DB."""
    # `check_same_thread=False` so the same connection can be re-used in async
    # tool-calling scenarios some agent frameworks employ.
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def _query_one(sql: str, params: tuple) -> Union[int, float]:
    cur = _get_conn().cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data not found in database.")
    return row[0]

###############################################################################
# PUBLIC TOOLS (visible to the agent)                                        #
###############################################################################

def list_available_categories() -> List[str]:
    """Return the list of all category names present in the database."""
    cur = _get_conn().cursor()
    cur.execute("SELECT name FROM categories ORDER BY name;")
    return [r[0] for r in cur.fetchall()]


def get_category_description(category_name: str) -> str:
    """Return the human-readable description for a given category name."""
    return _query_one(
        "SELECT description FROM categories WHERE name = ?;",
        (category_name,),
    )


def get_category_id(category_name: str) -> int:
    """Translate a category *name* to its internal numeric ID."""
    return int(
        _query_one(
            "SELECT id FROM categories WHERE name = ?;",
            (category_name,),
        )
    )


def list_available_fiscal_years() -> List[int]:
    """Return a list of the fiscal years contained in the database."""
    cur = _get_conn().cursor()
    cur.execute("SELECT year FROM fiscal_years ORDER BY year;")
    return [int(r[0]) for r in cur.fetchall()]


def get_fiscal_year_id(year: int) -> int:
    """Translate a calendar year (e.g., 2010) to its internal numeric ID."""
    return int(
        _query_one(
            "SELECT id FROM fiscal_years WHERE year = ?;",
            (year,),
        )
    )


def get_earnings_amount(category_id: int, fiscal_year_id: int) -> float:
    """Return the amount (in millions USD) for the given IDs."""
    return float(
        _query_one(
            """
            SELECT amount_millions
            FROM earnings_amounts
            WHERE category_id = ? AND fiscal_year_id = ?;
            """,
            (category_id, fiscal_year_id),
        )
    )


def compute_ratio(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator * 100* without any rounding."""
    if denominator == 0:
        raise ValueError("Denominator must be non-zero for ratio computation.")
    return (numerator / denominator) * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a numeric value as a percentage string with given precision."""
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(round(value, decimals))