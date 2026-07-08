import sqlite3
from pathlib import Path
from typing import Union

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_db_connection():
    """Return a connection to the local synthetic finance SQLite database."""
    return sqlite3.connect(_DB_PATH)


def get_capital_ratio(fiscal_year: int, ratio_type: str) -> float:
    """
    Retrieve the numeric value of a specific regulatory capital ratio for the
    given fiscal year.

    Parameters
    ----------
    fiscal_year : int
        The year for which the ratio is requested (e.g., 2009).
    ratio_type : str
        The ratio identifier (e.g., "tier_1_capital", "tier_1_common").

    Returns
    -------
    float
        The ratio value expressed as a numeric percentage (e.g., 11.67 for
        11.67%).
    """
    query = (
        "SELECT ratio_value FROM capital_ratios "
        "WHERE fiscal_year = ? AND ratio_type = ? LIMIT 1"
    )
    with _get_db_connection() as conn:
        cur = conn.execute(query, (fiscal_year, ratio_type))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No entry found for year {fiscal_year} and ratio '{ratio_type}'."
            )
        return float(row[0])


def compute_difference(value_new: Union[int, float], value_old: Union[int, float]) -> float:
    """
    Compute the arithmetic difference between two numeric ratio values.

    This is helpful for agents that first gather individual values and then
    need to reason about the change.

    The function simply returns (value_new - value_old).
    """
    return round(float(value_new) - float(value_old), 2)


def format_percentage(change_value: Union[int, float]) -> str:
    """
    Format a numeric change value into the percentage string representation
    used in the original report (e.g., -0.25 -> "-.25%", 1.0 -> "1%").
    """
    change_value = float(change_value)
    if change_value < 0:
        formatted = f"-{str(abs(change_value)).lstrip('0')}%"
    else:
        formatted = f"{str(change_value).lstrip('0')}%"
    return formatted
