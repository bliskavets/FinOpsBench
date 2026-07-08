import os
import sqlite3
from typing import List, Union

# Default database name. The tests will always create the DB at this path
# using ``synthetic_db_generator.py`` before the tools are invoked.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    """Open a read-only SQLite connection to the synthetic finance DB."""
    # `mode=ro` makes sure we never accidentally mutate the DB from a tool.
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def list_period_labels() -> List[str]:
    """Return all period labels that are present in the effective_price_history table.

    A *period label* is the textual identifier such as
    "fiscal 2012 december 2011" or "fiscal 2012 july 2012" that appears in
    the company disclosures.  These values are needed as keys when calling
    other tools.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT period_label FROM effective_price_history ORDER BY period_date")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_effective_price(period_label: str) -> Union[float, None]:
    """Return the effective price per share (USD) for the given *period label*.

    Parameters
    ----------
    period_label : str
        The exact label as stored in the database.  You can obtain the list of
        available labels via `list_period_labels()`.

    Returns
    -------
    float | None
        The effective price for that period, or ``None`` if the label does not
        exist.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT effective_price FROM effective_price_history WHERE period_label = ?",
            (period_label,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def calculate_percentage_change(old_price: float, new_price: float, decimal_places: int = 1) -> str:
    """Calculate the percentage change from *old_price* to *new_price*.

    The result is rounded to the specified number of decimal places and
    returned as a string with a trailing percent sign, e.g. "23.3%".
    """
    if old_price == 0:
        raise ValueError("old_price must be non-zero to compute percentage change.")
    change = (new_price - old_price) / old_price * 100
    rounded = round(change, decimal_places)
    return f"{rounded}%"