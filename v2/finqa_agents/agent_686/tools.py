import sqlite3
from typing import Dict

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Internal helpers (not meant to be exposed as tools)
# -----------------------------------------------------------------------------

def _get_db_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return sqlite3 connection to the synthetic finance DB (read-only)."""
    # `check_same_thread=False` allows reuse of the connection from different
    # threads in case an agent implementation goes multi-threaded.
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = lambda cur, row: row[0]  # return single column directly
    return conn


def _fetch_amount(line_item_key: str, conn: sqlite3.Connection) -> float:
    """Fetch `amount_thousands` for a given `line_item` (case-insensitive)."""
    query = """
        SELECT amount_thousands
        FROM purchase_allocation
        WHERE LOWER(line_item) = LOWER(?)
        LIMIT 1;
    """
    cur = conn.execute(query, (line_item_key,))
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Line item '{line_item_key}' not found in database.")
    return float(res)

# -----------------------------------------------------------------------------
# Public tools available to the agent
# -----------------------------------------------------------------------------

def retrieve_goodwill_amount() -> float:
    """Return the goodwill amount (in thousands of dollars) from the purchase-price allocation table."""
    conn = _get_db_connection()
    try:
        return _fetch_amount("goodwill", conn)
    finally:
        conn.close()


def retrieve_total_purchase_allocation() -> float:
    """Return the total purchase allocation amount (in thousands of dollars)."""
    conn = _get_db_connection()
    try:
        # Either of the labels can be present – but we intentionally expose only one
        return _fetch_amount("total_purchase_allocation", conn)
    finally:
        conn.close()


def list_all_purchase_allocation_items() -> Dict[str, float]:
    """Return a dictionary of all line-items and their amounts (in thousands).

    This provides the agent with a complete view of the purchase-price allocation
    should it need to inspect the data before deciding which numbers to use.
    """
    conn = _get_db_connection()
    conn.row_factory = sqlite3.Row
    cur = conn.execute("SELECT line_item, amount_thousands FROM purchase_allocation;")
    data = {row["line_item"]: row["amount_thousands"] for row in cur.fetchall()}
    conn.close()
    return data


def calculate_percentage(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Return `numerator` as a percentage of `denominator`.

    If `round_to_int` is True (default) the result is rounded to the nearest
    whole number and returned as a string with a trailing '%'.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")

    pct = (numerator / denominator) * 100.0
    if round_to_int:
        pct = round(pct)
        return f"{int(pct)}%"
    return f"{pct}%"