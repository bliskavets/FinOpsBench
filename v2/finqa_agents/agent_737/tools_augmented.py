import sqlite3
from typing import List, Optional

"""
Augmented Toolset for Synthetic Finance Environment
--------------------------------------------------
These tools expose *selected* data from the augmented SQLite database created
by `synthetic_db_generator_augmented.py`.  They are intentionally granular so
that answering the evaluation question requires chaining several calls.

All numeric amounts are expressed **in millions of USD** (as in the source
scenario).  Percentages are expressed as plain floats; formatting with a
trailing "%" is left to the caller.
"""

DB_PATH = "synthetic_finance.db"  # Default location for the augmented database

# ---------------------------------------------------------------------------
# Generic internal helpers (not exported as tools)
# ---------------------------------------------------------------------------

def _open(db_path: Optional[str] = None):
    """Return a SQLite connection to the database (caller must close)."""
    return sqlite3.connect(db_path or DB_PATH)


# ---------------------------------------------------------------------------
# Tool 1 ─────────────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def get_company_id(company_name: str, db_path: Optional[str] = None) -> int:
    """Return the internal database ID for a company with an exact *case-insensitive*
    name match.

    Example
    -------
    >>> cid = get_company_id("CME Group")
    """
    conn = _open(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM companies WHERE LOWER(name) = LOWER(?)
            """,
            (company_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in database.")
        return int(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 2 ─────────────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def get_line_item_id(line_item_name: str, db_path: Optional[str] = None) -> int:
    """Return the internal ID for a financial line item (exact case-insensitive
    match).
    """
    conn = _open(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM line_items WHERE LOWER(name) = LOWER(?)
            """,
            (line_item_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Line item '{line_item_name}' not found in database.")
        return int(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 3 ─────────────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def get_financial_amount(company_id: int, line_item_id: int, year: int, *, db_path: Optional[str] = None) -> float:
    """Fetch the *amount* recorded for `company_id` / `line_item_id` / `year`.

    Parameters
    ----------
    company_id : int
        Internal identifier for the company (see `get_company_id`).
    line_item_id : int
        Internal identifier for the line item (see `get_line_item_id`).
    year : int
        Fiscal/calendar year.
    db_path : str, optional
        Custom path to the SQLite database.
    """
    conn = _open(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
              FROM financial_data
             WHERE company_id = ?
               AND line_item_id = ?
               AND year = ?
            """,
            (company_id, line_item_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No amount stored for company_id={company_id}, "
                f"line_item_id={line_item_id}, year={year}."
            )
        return float(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 4 ─────────────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from `old_value` to `new_value`.

    The return value is a float, e.g. 3.2 represents +3.2 %.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of 0.")
    return (new_value - old_value) / old_value * 100.0


# ---------------------------------------------------------------------------
# Bonus Utility Tools (possible distractions) ───────────────────────────────
# ---------------------------------------------------------------------------

def list_company_names(db_path: Optional[str] = None) -> List[str]:
    """Return a sorted list of *all* company names present in the database."""
    conn = _open(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name ASC;")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def list_line_items(db_path: Optional[str] = None) -> List[str]:
    """Return all line-item names available in the database."""
    conn = _open(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM line_items ORDER BY name ASC;")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()
