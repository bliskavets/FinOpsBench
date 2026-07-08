import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Helper to create a read-only connection to the synthetic database."""
    # We purposely open and close a new connection on every call to keep the
    # individual tool functions stateless. This also avoids sharing cursors
    # across threads if the agent decides to execute tools concurrently.
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Core tools (only a minimal, but sufficient, subset for solving the task)
# ---------------------------------------------------------------------------

def get_commodity_id_by_name(commodity_name: str) -> Optional[int]:
    """Return the internal database id for a given commodity name.
    Example use-case: an agent can first resolve the commodity name to the
    surrogate key used inside the DB. Returns None if the commodity does not
    exist.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM commodities WHERE LOWER(name) = LOWER(?)", (commodity_name,))
        row = cur.fetchone()
        return row[0] if row else None


def get_yearly_average_price(commodity_id: int, year: int) -> Optional[float]:
    """Given a commodity_id (see get_commodity_id_by_name) and a calendar year,
    return the recorded average price for that commodity in the specified year.
    The price is returned as a floating-point number. Returns None if no record
    is found.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT average_price
            FROM prices
            WHERE commodity_id = ? AND year = ?
            """,
            (commodity_id, year),
        )
        row = cur.fetchone()
        return row[0] if row else None


def calculate_percentage(part: float, whole: float, precision: int = 2) -> str:
    """Utility helper that converts a ratio to a human-readable percentage.
    The function rounds the result to the specified number of decimal places
    and appends the % sign, e.g. 0.0553 -> "5.53%".
    """
    if whole == 0:
        raise ValueError("Cannot compute percentage; denominator is zero.")
    percentage_value = (part / whole) * 100
    return f"{percentage_value:.{precision}f}%"