import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

"""tools_augmented.py – a richer set of abstractions on top of the augmented
synthetic_finance.db SQLite database.

The purpose of this file is two-fold:
1. Expose JUST ENOUGH high-level functions for a competent agent to answer
   questions about the data (in our case, the percent change in net revenue
   from 2013 to 2014).
2. Offer a handful of extra, tempting but ultimately irrelevant helpers that
   can act as distractors during tool-selection.
"""

###############################################################################
# Low-level DB helper (not exposed to the agent)
###############################################################################

_DB_PATH = Path("synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    """Return a *new* SQLite connection to the augmented finance DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {_DB_PATH.resolve()}. Have you generated it "
            "with synthetic_db_generator_augmented.py?"
        )
    return sqlite3.connect(_DB_PATH)


###############################################################################
# Core tools (helpful for the correct reasoning chain)
###############################################################################

def list_available_metrics() -> List[str]:
    """Return the list of all financial metric names stored in the database."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def fetch_metric_id(metric_name: str) -> int:
    """Return the internal numeric identifier for a metric.

    Parameters
    ----------
    metric_name : str
        The *exact* name of the metric (case-insensitive match).

    Raises
    ------
    ValueError : if the metric does not exist.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM metrics WHERE LOWER(name) = LOWER(?)", (metric_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found in database.")
        return row[0]


def fetch_metric_value(year: int, metric_id: int) -> int:
    """Return the *value in millions of USD* for the given metric and year."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value_mn
            FROM yearly_metrics
            WHERE year = ? AND metric_id = ?;
            """,
            (year, metric_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No entry for metric_id={metric_id} in year {year}.")
        return row[0]


def calculate_percent_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Compute percentage change from old_value to new_value (rounded to 1 decimal)."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent change when old value is zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, 1)

###############################################################################
# Supplementary / distractor tools (not needed for the correct plan)
###############################################################################

def list_divisions() -> List[str]:
    """Return all company divisions stored in the DB (noise helper)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM divisions ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def fetch_revenue_component(year: int, division_name: str, component_name: str) -> Tuple[int, str]:
    """Return the amount (in millions) of a specific revenue component.

    This helper is a *distractor*: the information it returns is not required
    to answer the target question but might look attractive to an unwary
    agent.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM divisions WHERE LOWER(name)=LOWER(?)", (division_name,))
        div_row = cur.fetchone()
        if div_row is None:
            raise ValueError(f"Division '{division_name}' not found.")
        div_id = div_row[0]

        cur.execute(
            """
            SELECT amount_mn
            FROM revenue_components
            WHERE year = ? AND division_id = ? AND LOWER(component)=LOWER(?);
            """,
            (year, div_id, component_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data for component '{component_name}' in division '{division_name}' year {year}."
            )
        return row[0], "millions USD"


def get_metric_trend(metric_name: str, start_year: int, end_year: int) -> List[Tuple[int, int]]:
    """Return a chronological list of (year, value) between start_year and end_year.

    Another distractor tool: it provides a multi-year trend which is *not*
    needed to compute a simple two-year percent change.
    """
    metric_id = fetch_metric_id(metric_name)
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year, value_mn
            FROM yearly_metrics
            WHERE metric_id = ? AND year BETWEEN ? AND ?
            ORDER BY year;
            """,
            (metric_id, start_year, end_year),
        )
        return cur.fetchall()