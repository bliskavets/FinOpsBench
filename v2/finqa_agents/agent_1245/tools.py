import os
import sqlite3
from typing import List, Optional, Dict

"""
A lightweight toolset that provides controlled (read-only) access to the synthetic
SQLite finance database created by `synthetic_db_generator.py`.

Only high-level abstractions are exposed – there is **no** raw SQL interface so
that an autonomous agent has to reason about which tool to call and in what
order to retrieve the information required to answer the question.

Available helper functions ("tools"):

1. list_all_contractual_obligation_categories() -> List[str]
   Returns a list with the textual names of every category that appears in the
   `contractual_obligations` table.  The agent can inspect the available
   categories and decide which one is relevant.

2. get_amount_for_category_and_timeframe(category: str, timeframe: str) -> float
   Returns the numeric amount (as stored in the database) for the selected
   category and timeframe.  Valid timeframe strings (case-insensitive):
       "total", "less_than_1_year", "one_to_three_years",
       "four_to_five_years", "after_five_years"

   If the combination is not found, `None` is returned.

NOTE: Internally the functions open the database in READ-ONLY mode.  The path is
obtained from the environment variable `SYNTHETIC_DB_PATH` and defaults to
`synthetic_finance.db` when the variable is not set.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_db_path() -> str:
    return os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    # Open the database in read-only mode if the underlying OS allows URI paths.
    db_path = _get_db_path()
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_all_contractual_obligation_categories() -> List[str]:
    """Return all distinct category names from the contractual_obligations table."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT category FROM contractual_obligations ORDER BY category;")
        rows = [row[0] for row in cur.fetchall()]
    return rows


def get_amount_for_category_and_timeframe(category: str, timeframe: str) -> Optional[float]:
    """Return the monetary amount for the (category, timeframe) pair.

    Parameters
    ----------
    category : str
        The textual category name exactly as it appears in the database (case-insensitive match).
    timeframe : str
        One of the predefined buckets: "total", "less_than_1_year", "one_to_three_years",
        "four_to_five_years", "after_five_years" (case-insensitive).

    Returns
    -------
    float or None
        The stored amount, or None when the pair is not found / invalid.
    """
    column_map: Dict[str, str] = {
        "total": "total",
        "less_than_1_year": "less_than_1_year",
        "one_to_three_years": "one_to_three_years",
        "four_to_five_years": "four_to_five_years",
        "after_five_years": "after_five_years",
    }

    timeframe_normalized = timeframe.lower()
    if timeframe_normalized not in column_map:
        raise ValueError(
            f"Invalid timeframe '{timeframe}'. Valid options are: {', '.join(column_map.keys())}."
        )

    column_name = column_map[timeframe_normalized]

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT {column_name}
              FROM contractual_obligations
             WHERE lower(category) = lower(?)
            """,
            (category,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return row[0]
