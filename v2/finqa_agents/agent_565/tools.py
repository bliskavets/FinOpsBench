import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (kept private – *not* exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple):
    """Internal helper that runs a SELECT returning a single row/column."""
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data is not available in the database.")
    return row[0]

# ---------------------------------------------------------------------------
# Tools available to an agent
# ---------------------------------------------------------------------------


def get_segment_sales_million(segment: str, year: int) -> float:
    """Return net sales (in millions USD) for a given business *segment* and *year*.

    Example:
        >>> get_segment_sales_million("North American Consumer Packaging", 2015)
        1900.0
    """
    return float(_fetch_single_value(
        """SELECT sales_million FROM segment_sales WHERE segment = ? AND year = ?""",
        (segment, year),
    ))


def get_total_consumer_packaging_sales_million(year: int) -> float:
    """Return total Consumer Packaging net sales (in millions USD) for the given *year*."""
    return float(_fetch_single_value(
        """SELECT sales_million FROM segment_sales WHERE segment = 'Total Consumer Packaging' AND year = ?""",
        (year,),
    ))