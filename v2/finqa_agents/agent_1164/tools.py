import sqlite3
from functools import lru_cache
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

###############################################################################
# Internal DB helpers (not exposed as tools)                                 #
###############################################################################


def _open_connection():
    return sqlite3.connect(DB_PATH)


###############################################################################
# Public tools – every function below is meant to be callable by an agent.   #
###############################################################################

def list_reorg_item_categories(year: int) -> List[str]:
    """Return a list of all reorganization-item category names that exist for the
    supplied fiscal year.  This is useful when the exact text of the category
    is not known and the user needs to discover the valid category names.
    """
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT category
            FROM reorganization_items
            WHERE year = ?
            ORDER BY category COLLATE NOCASE
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_amount_for_category(year: int, category_exact_name: str) -> float:
    """Return the numeric amount (in millions of USD) for a specific category and
    fiscal year.  The *category_exact_name* must match the text stored in the
    database (case-insensitive match is accepted).  If no record exists, an
    exception is raised.
    """
    with _open_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM reorganization_items
            WHERE year = ? AND LOWER(category) = LOWER(?)
            """,
            (year, category_exact_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No entry found for category '{category_exact_name}' in year {year}."
            )
        return float(row[0])


def compute_percentage_change(new_value: float, reference_value: float, precision: int = 1) -> str:
    """Compute the percentage change from *reference_value* to *new_value* and
    return it formatted as a string with the requested *precision*, followed by
    a percent sign, e.g. "-83.6%".  The sign indicates the direction of change.
    """
    if reference_value == 0:
        raise ZeroDivisionError("reference_value (denominator) cannot be zero")
    percent = (new_value - reference_value) / reference_value * 100
    formatted = f"{percent:.{precision}f}%"
    # Remove leading + sign if positive so that we mimic common financial style
    if formatted.startswith("+"):
        formatted = formatted[1:]
    return formatted

###############################################################################
# Convenience (multi-hop) helper – exposed to the agent for direct use.      #
###############################################################################

def get_percentage_change_for_category(category_exact_name: str, year_new: int, year_old: int) -> str:
    """Return the percentage change of a single category between *year_old* and
    *year_new*.  Internally, this is a two-step process that calls
    `get_amount_for_category` twice and then `compute_percentage_change`.  The
    helper is exposed to allow the agent to either use the full pipeline in one
    hop or explore the individual lower-level tools.  The answer is formatted
    the same way as `compute_percentage_change`.
    """
    new_val = get_amount_for_category(year_new, category_exact_name)
    old_val = get_amount_for_category(year_old, category_exact_name)
    return compute_percentage_change(new_val, old_val)