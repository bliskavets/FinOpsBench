import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities (internal, not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a sqlite3 connection to the synthetic finance DB.

    The connection is opened in read-only mode for safety. The function lazily
    opens the connection and keeps it cached so that multiple tool calls are
    cheap.
    """
    # We cache the connection object at the function attribute level so that
    # repeated calls do not open new file handles.
    if not hasattr(_get_connection, "_conn") or _get_connection._conn is None:
        # URI with read-only flag. Works for modern versions of SQLite.
        uri = f"file:{DB_PATH}?mode=ro"
        _get_connection._conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    return _get_connection._conn

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_cash_flow_categories() -> List[str]:
    """Return the list of cash-flow categories tracked by the company.

    A category represents one of the major sections of the statement of cash
    flows such as operating, investing or financing.  The list is derived from
    the database itself to ensure it stays consistent with the stored data.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM cash_flows ORDER BY category;")
    rows = cur.fetchall()
    return [row[0] for row in rows]


def get_cash_flow_amount(year: int, category: str) -> int:
    """Return the signed cash-flow amount (in USD millions) for a given year and category.

    Example: ``get_cash_flow_amount(2004, "operating")`` will return 2634.
    The sign convention follows standard accounting practice: investing cash
    flows are typically negative when cash is used and positive when cash is
    generated.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount FROM cash_flows WHERE year = ? AND category = ?;
        """,
        (year, category),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No cash-flow entry found for year={year}, category='{category}'.")
    return row[0]


def calculate_net_change_in_cash(year: int) -> int:
    """Compute the net change in cash for the specified year.

    The function sums the cash flows from the three major categories present
    in the database for that year and returns the total (operating + investing
    + financing).
    """
    total = 0
    for cat in list_cash_flow_categories():
        total += get_cash_flow_amount(year, cat)
    return total
