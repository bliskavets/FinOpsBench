import sqlite3
import os

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools).
# ---------------------------------------------------------------------------

def _connect():
    """Return a connection to the synthetic finance SQLite database."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. Make sure the "
            f"database has been generated before calling the tools."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def list_cash_flow_categories():
    """
    Return a list of all distinct cash-flow line-item categories that exist in
    the synthetic finance database.  Example output:
        ["net cash used in investing activities", "net cash provided by operating activities", ...]
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT category FROM cash_flow ORDER BY category ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def list_years_for_category(category: str):
    """
    Given the exact name of a cash-flow category, return the list of fiscal
    years (integers) for which the database stores an amount.  The list is
    returned in ascending order.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT DISTINCT fiscal_year FROM cash_flow WHERE category = ? ORDER BY fiscal_year ASC;",
            (category,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def get_cash_flow_amount(category: str, year: int):
    """
    Return the cash-flow amount (in thousands of USD, signed integer) for the
    given category and fiscal year.  For example, passing
        category="net cash used in investing activities", year=2010
    would return -95329.
    Raises a ValueError if the (category, year) pair is not present.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_thousands FROM cash_flow WHERE category = ? AND fiscal_year = ?;",
            (category, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cash-flow figure found for category='{category}' and year={year}."
            )
        return row[0]
    finally:
        conn.close()