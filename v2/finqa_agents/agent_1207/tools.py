import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _query_single_value(query: str, params: List):
    """Helper that runs *query* against the synthetic DB and returns the first column
    of the first row.  All tools that need DB access delegate to this low-level helper so
    that only vetted SQL statements live in one place.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned from database for params: " + str(params))
        return row[0]


# ---------------------------------------------------------------------------
#                        Tools exposed to the agent
# ---------------------------------------------------------------------------

def list_available_translation_adjustment_years() -> List[int]:
    """Return a list of all years for which cumulative translation-adjustment balances
    exist.  Useful for discovery when the agent does not know which years are stored.
    """
    query = "SELECT year FROM translation_adjustments ORDER BY year;"
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(query).fetchall()
    return [r[0] for r in rows]


def get_translation_adjustment_balance(year: int) -> float:
    """Return the cumulative translation-adjustment balance (in millions of dollars)
    that resides in Accumulated Other Comprehensive Income for the specified *year*.
    """
    query = "SELECT balance_millions FROM translation_adjustments WHERE year = ?;"
    return _query_single_value(query, [year])


def divide_and_round(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Divide *numerator* by *denominator* and round the result to *decimals* decimal
    places.  A generic arithmetic helper so the agent does not have to perform the
    calculation manually.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a ratio.")
    return round(numerator / denominator, decimals)


__all__ = [
    "list_available_translation_adjustment_years",
    "get_translation_adjustment_balance",
    "divide_and_round",
]