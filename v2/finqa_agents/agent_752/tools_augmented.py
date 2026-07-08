import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Union

"""
-------------------------------------------------------------------------------
Tools – augmented version
-------------------------------------------------------------------------------
These helper functions form the abstraction layer that an autonomous agent must
use in order to retrieve information from the *augmented* synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

We intentionally provide several overlapping and partially‐distracting helpers
so that an agent has to craft a non-trivial reasoning chain:

1.   Discover the set of *all* high-level categories that exist.
2.   Pick the categories that matter for the classical cash-flow statement
     (Operating, Investing, Financing) while ignoring the "FX" red-herring.
3.   For each chosen category obtain the *detail* lines and aggregate them.
4.   (Optional) Explore miscellaneous payments which look relevant but are not
     required for the final answer – these are included to increase the search
     space and the likelihood of detours.
-------------------------------------------------------------------------------
"""

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers
###############################################################################

def _open_conn():
    """Return a read-only SQLite connection to our finance database."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# Public tool set
###############################################################################

def list_all_categories() -> List[str]:
    """Return *all* category names present in the DB (ordered alphabetically)."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_category_id(name: str) -> int:
    """Translate a human-readable *name* into its internal numeric ID.

    Raises KeyError if the category does not exist (case-insensitive search).
    """
    rows = _fetchall(
        "SELECT id FROM categories WHERE LOWER(name) = LOWER(?);", (name,)
    )
    if not rows:
        raise KeyError(f"Unknown category: {name}")
    return int(rows[0][0])


def list_cash_flow_subtypes(year: Union[int, str], category_name: str) -> List[str]:
    """List every *sub_type* of cash-flow stored for the given year/category."""
    cid = get_category_id(category_name)
    rows = _fetchall(
        """
        SELECT DISTINCT sub_type
          FROM cash_flow_details
         WHERE year = ? AND category_id = ?
         ORDER BY sub_type;
        """,
        (int(year), cid),
    )
    return [r[0] for r in rows]


def get_cash_flow_component(year: Union[int, str], category_name: str, sub_type: str) -> float:
    """Return the *amount* (in millions) for a specific detail line.

    Example:  get_cash_flow_component(2016, "Investing", "CapEx")  ➜  -600.0
    """
    cid = get_category_id(category_name)
    rows = _fetchall(
        """
        SELECT amount
          FROM cash_flow_details
         WHERE year = ? AND category_id = ? AND LOWER(sub_type) = LOWER(?);
        """,
        (int(year), cid, sub_type),
    )
    if not rows:
        raise KeyError(
            f"No cash-flow detail for year={year}, category={category_name}, sub_type={sub_type}"
        )
    return float(rows[0][0])


def sum_cash_flow_category(year: Union[int, str], category_name: str) -> float:
    """Convenience helper: aggregate *all* detail rows of a category/year."""
    cid = get_category_id(category_name)
    rows = _fetchall(
        """
        SELECT SUM(amount)
          FROM cash_flow_details
         WHERE year = ? AND category_id = ?;
        """,
        (int(year), cid),
    )
    return float(rows[0][0] or 0.0)

# ---------------------------------------------------------------------------
# Distracting / supplementary helpers
# ---------------------------------------------------------------------------

def list_misc_payment_fields() -> List[str]:
    """Return names of non-cash-flow fields stored in `miscellaneous_payments`."""
    rows = _fetchall("PRAGMA table_info(miscellaneous_payments);")
    # first column is 'year' ➜ skip index 0
    return [r[1] for r in rows[1:]]


def get_misc_payment(year: Union[int, str], field: str) -> float:
    """Return the amount (in millions) for a miscellaneous payment field."""
    allowed = set(list_misc_payment_fields())
    if field not in allowed:
        raise KeyError(f"Unknown misc field: {field}. Allowed: {sorted(allowed)}")
    rows = _fetchall(
        f"SELECT {field} FROM miscellaneous_payments WHERE year = ?;", (int(year),)
    )
    if not rows or rows[0][0] is None:
        raise KeyError(f"No value for {field} in {year}")
    return float(rows[0][0])

###############################################################################
# What we explicitly export for *agentic* use
###############################################################################

__all__ = [
    "list_all_categories",
    "get_category_id",
    "list_cash_flow_subtypes",
    "get_cash_flow_component",
    "sum_cash_flow_category",
    "list_misc_payment_fields",
    "get_misc_payment",
]