import sqlite3
from pathlib import Path
from typing import List, Tuple

# Default location of the synthetic database.  
# All tools will look for the database file in the current working directory
# unless a different path is supplied.
DB_FILE = Path("synthetic_finance.db")


def _get_connection(db_path: Path = DB_FILE):
    """Internal helper that yields a SQLite connection to the synthetic DB."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found at {db_path}. Make sure synthetic_db_generator.py was executed first."
        )
    conn = sqlite3.connect(db_path)
    return conn


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_all_available_metrics() -> List[str]:
    """Return a sorted list of all distinct metric names stored in the database.

    Useful for discovering what kinds of share statistics are tracked.  
    Example usage: an agent may call this first, learn that the metric
    "weighted_avg_shares_diluted" exists, and subsequently query specific
    years for that metric.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT metric FROM share_metrics")
        metrics = sorted(r[0] for r in cur.fetchall())
    return metrics


def get_metric_value_for_year(metric_name: str, year: int) -> float:
    """Retrieve the numeric value of a specified metric for a given year.

    Parameters
    ----------
    metric_name : str
        The name of the metric (e.g., "weighted_avg_shares_diluted").
    year : int
        Four-digit calendar year of interest.

    Returns
    -------
    float
        The stored value for the requested metric/year combination.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM share_metrics
            WHERE metric = ? AND year = ?
            """,
            (metric_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry found for metric '{metric_name}' in year {year}.")
        return float(row[0])


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Positive result indicates an increase; negative indicates a decrease.

    Example:  
        calculate_percentage_change(100, 90) -> -10.0
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when calculating percentage change.")
    return (new_value - old_value) / old_value * 100


def format_percentage(value: float, round_to: int = 0) -> str:
    """Format a numeric percentage as a string with a percent sign.

    Parameters
    ----------
    value : float
        Raw percentage value (e.g., -4.123).
    round_to : int, default 0
        Number of decimal places to round to before formatting.

    Returns
    -------
    str
        Formatted percentage string such as "-4%" or "2.5%".
    """
    rounded = round(value, round_to)
    # The sign is automatically handled by formatting; keep trailing zeros only if decimals requested
    if round_to == 0:
        rounded = int(rounded)  # ensure things like 2.0 show as 2
    return f"{rounded}%"