import sqlite3
from pathlib import Path
from typing import Optional

_DB_PATH = Path("synthetic_finance.db")


def _open_connection(db_path: Path = _DB_PATH):
    """Open a read-only connection to the synthetic finance database."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{db_path}' not found. Run synthetic_db_generator.py first."
        )
    # URI mode with immutable=1 opens the DB in read-only mode which is a safe default
    return sqlite3.connect(f"file:{db_path}?immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Data-retrieval tools
# ---------------------------------------------------------------------------

def get_operating_profit(segment: str, year: int) -> float:
    """Return the operating profit (in millions USD) for the given business segment and year.

    Parameters
    ----------
    segment : str
        Business segment name, e.g. "Aeronautics".
    year : int
        Fiscal year, e.g. 2014.

    Returns
    -------
    float
        Operating profit value.
    """
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT operating_profit
            FROM segment_financials
            WHERE segment = ? AND year = ?
            """,
            (segment, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No operating-profit data found for segment '{segment}' and year {year}."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Computation / helper tools
# ---------------------------------------------------------------------------

def calculate_growth_rate(current_value: float, previous_value: float) -> float:
    """Compute the percentage growth rate between two numeric values.

    Formula: (current - previous) / previous * 100
    """
    if previous_value == 0:
        raise ZeroDivisionError("Previous value is zero; growth rate is undefined.")
    return (current_value - previous_value) / previous_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string with the given number of decimal places."""
    return f"{value:.{decimals}f}%"