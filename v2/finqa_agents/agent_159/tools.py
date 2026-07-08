import sqlite3
from pathlib import Path
from typing import Union

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper that hides direct SQL from the agent.  Each public function below
# is a TOOL that the agent may call.  They provide small, composable pieces of
# information so that the answer is reachable only via a multi-hop plan.
# ---------------------------------------------------------------------------

def _fetch_single_value(metric_key: str, year: int) -> float:
    """Low-level helper (NOT exposed as a tool).
    Returns the numeric value stored in the DB for the given metric & year."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM financial_metrics
        WHERE metric_name = ? AND year = ?
        """,
        (metric_key.lower(), year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for metric '{metric_key}' in year {year}.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_basic_net_income_loss_attributable_to_common_shareholders(year: int) -> float:
    """Return the *basic* net income (loss) attributable to common shareholders for the specified year.

    Example::
        >>> get_basic_net_income_loss_attributable_to_common_shareholders(2008)
        48777.0
    """
    metric_key = "basic net income (loss) attributable to common shareholders"
    return _fetch_single_value(metric_key, year)


def get_diluted_net_income_loss_attributable_to_common_shareholders(year: int) -> float:
    """Return the *diluted* net income (loss) attributable to common shareholders for the specified year.

    Example::
        >>> get_diluted_net_income_loss_attributable_to_common_shareholders(2008)
        51417.0
    """
    metric_key = "diluted net income (loss) attributable to common shareholders"
    return _fetch_single_value(metric_key, year)


def calculate_percentage_ratio(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Compute *numerator / denominator* expressed as a percentage (e.g. returns 94.9 for 94.9%).

    Raises ZeroDivisionError if denominator is zero.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot divide by zero.")
    return float(numerator) / float(denominator) * 100.0


def format_ratio_as_percentage(value: Union[int, float], decimals: int = 1) -> str:
    """Format a numeric ratio (e.g. 94.8873) into a human-readable string with a trailing % sign.

    Example::
        >>> format_ratio_as_percentage(94.8873)
        '94.9%'
    """
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(value)