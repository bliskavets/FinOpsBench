import sqlite3
from pathlib import Path
from typing import List, Dict

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _ensure_db_exists():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic finance database does not exist at the expected location: "
            f"{_DB_PATH}. Make sure to run synthetic_db_generator.py first."
        )


def _get_connection() -> sqlite3.Connection:
    """Utility helper that opens a read-only connection to the SQLite DB."""
    _ensure_db_exists()
    # URI mode with immutable=1 opens a read-only connection for safety
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro&immutable=1", uri=True)


# =============================================================================
#                              TOOLS FOR THE AGENT
# =============================================================================


def list_available_periods() -> List[str]:
    """Return a list of all period labels that appear in the cost schedule.

    Example return value: ["2018", "2019", "2020", "2021", "2022", "thereafter"]
    The list is sorted in the same order as stored in the database (insertion order).
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT period FROM cost_schedule ORDER BY rowid;"
        )
        periods = [row[0] for row in cursor.fetchall()]
    return periods


def get_cost_for_period(period: str) -> int:
    """Return the cost (in thousands of dollars) for a single given period.

    Parameters
    ----------
    period : str
        The period label, e.g., "2019" or "thereafter".

    Returns
    -------
    int
        Cost value expressed in *thousands* of dollars.
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT cost_in_thousands FROM cost_schedule WHERE period = ?;", (period,)
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"Period '{period}' not found in the cost schedule table.")
    return row[0]


def convert_thousands_to_dollars(amount_in_thousands: int) -> int:
    """Utility tool that converts a number expressed in thousands to plain dollars.

    While not strictly necessary to solve the main task, this can help an agent
    that wants to work with full-dollar figures instead of 'in thousands'.
    """
    return amount_in_thousands * 1_000
