"""
Tool definitions for the synthetic finance environment (non-augmented version).
These tools wrap *specific* read-only queries against the SQLite database that
was created by `synthetic_db_generator.py`.  No tool exposes raw SQL access –
all interaction is limited to the narrowly scoped helper functions below.

Each tool is equipped with a docstring that briefly explains what it does and
which arguments it expects.  The agent will have to chain two or more of these
functions in order to arrive at the final answer, thereby creating a multi-hop
reasoning path.
"""

import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location used by the db generator


def _fetch_single_value(year: int, metric_name: str) -> float:
    """Internal helper — query a single numeric value for the given year and
    metric name from the `financial_metrics` table.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
          FROM financial_metrics
         WHERE year = ?
           AND metric_name = ?
        """,
        (year, metric_name),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No entry found for metric '{metric_name}' in year {year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (exposed to the agent)
# ---------------------------------------------------------------------------

def get_operating_profit_margin_adjusted(year: int) -> float:
    """Return the *operating profit margin – as adjusted* for the specified year
    (e.g. 2015, 2016, 2017).

    Parameters
    ----------
    year : int
        Calendar year for which the operating profit margin (adjusted) is
        requested.

    Returns
    -------
    float
        The margin expressed as a raw number, **not** a percentage string
        (e.g. 14.6 for 14.6%).
    """
    return _fetch_single_value(year, "operating_profit_margin_adj")


def compute_difference(later_value: Union[int, float], earlier_value: Union[int, float]) -> float:
    """Compute the numeric difference between two values (later − earlier).

    The function rounds the result to one decimal place so that it matches the
    formatting used in the disclosure text (e.g. 1.6).

    Parameters
    ----------
    later_value : float | int
        The value from the later year.
    earlier_value : float | int
        The value from the earlier year.

    Returns
    -------
    float
        The rounded difference.
    """
    return round(float(later_value) - float(earlier_value), 1)


def format_as_percentage(value: Union[int, float]) -> str:
    """Format a numeric value using one decimal place followed by a percent sign.

    Example: 1.6 -> "1.6%"
    """
    return f"{float(value):.1f}%"