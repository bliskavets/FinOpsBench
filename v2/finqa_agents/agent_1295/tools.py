import sqlite3
from pathlib import Path
from typing import List, Dict

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ------------- Low-level internal helpers (not meant to be exposed) -------------

def _get_connection():
    """Opens a read-only SQLite connection to the synthetic finance DB."""
    # `uri=True` allows opening the DB in read-only mode using a URI.
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetchone(query: str, params=()):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row


def _fetchall(query: str, params=()):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

# ------------------------------------------------------------------------------
#                         PUBLICLY EXPOSED TOOLS
# ------------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return the list of all business segment names (e.g., ["IAN", "CMG"])."""
    rows = _fetchall("SELECT name FROM segments ORDER BY name")
    return [r[0] for r in rows]


def get_goodwill_balance(segment_name: str, year: int) -> float:
    """Return the goodwill balance (in millions) for the given segment and year.

    Parameters
    ----------
    segment_name : str
        The business segment code, for example "CMG" or "IAN".
    year : int
        The fiscal year (e.g., 2007, 2008, 2009).

    Returns
    -------
    float
        The goodwill balance amount in millions. Raises a ValueError if the
        segment or year is not found.
    """
    seg_row = _fetchone("SELECT id FROM segments WHERE name = ?", (segment_name.upper(),))
    if seg_row is None:
        raise ValueError(f"Unknown segment: {segment_name}")
    seg_id = seg_row[0]

    bal_row = _fetchone(
        "SELECT amount FROM goodwill_balances WHERE segment_id = ? AND year = ?",
        (seg_id, year),
    )
    if bal_row is None:
        raise ValueError(f"No goodwill balance for segment {segment_name} in year {year}")
    return float(bal_row[0])


def calculate_percentage_decrease(original_value: float, new_value: float) -> float:
    """Compute the percentage decrease from original_value to new_value.

    A positive result represents a decrease; negative means an increase.
    """
    if original_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a zero base value.")
    return (original_value - new_value) / original_value * 100.0


def format_as_percentage(value: float, decimals: int = 2) -> str:
    """Format a float as a percentage string with the given number of decimals."""
    return f"{value:.{decimals}f}%"