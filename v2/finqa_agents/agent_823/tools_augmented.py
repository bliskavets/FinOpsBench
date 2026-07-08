import sqlite3
from functools import lru_cache
from typing import List, Tuple

"""
A richer collection of tools that sit on top of the *augmented* SQLite database
produced by `synthetic_db_generator_augmented.py`.

Only a subset of the tools are strictly required to answer the core question
about the change in the health-care trend rate, but several additional helpers
and distractors are provided in order to enlarge the branch-factor of the
search space an agent will face.

All numerical percentage values are returned as *raw* numbers – e.g. `7.5`
represents 7.50 %.
"""

DB_PATH = "synthetic_finance.db"


@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached connection to the local SQLite DB (read-only mode)."""
    # The `uri=True` argument allows us to open the database in read-only mode
    # which is marginally safer for multi-process test runs.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# High-level finance domain tools (useful)
# ---------------------------------------------------------------------------

def list_all_plan_names() -> List[str]:
    """Return the names of all benefit plans tracked in the database."""
    cur = _get_connection().cursor()
    cur.execute("SELECT name FROM Plans ORDER BY name;")
    return [row[0] for row in cur.fetchall()]


def list_years_for_plan_category(plan_name: str, category_name: str) -> List[int]:
    """Return all *calendar* years for which a given `plan_name` and
    `category_name` combination has an entry in the TrendRates table."""
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT Y.calendar_year
        FROM TrendRates  T
        JOIN Years       Y  ON Y.id = T.year_id
        JOIN Plans       P  ON P.id = T.plan_id
        JOIN RateCategories C ON C.id = T.category_id
        WHERE P.name = ? AND C.name = ?
        ORDER BY Y.calendar_year;
        """,
        (plan_name, category_name),
    )
    return [int(r[0]) for r in cur.fetchall()]


def fetch_trend_rate(plan_name: str, category_name: str, year: int) -> float:
    """Fetch the *numeric* trend-rate value for the specified triple.

    Example
    -------
    >>> fetch_trend_rate("U.S. Retiree", "next_year", 2017)
    7.5
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT T.value
        FROM TrendRates  T
        JOIN Years       Y  ON Y.id = T.year_id
        JOIN Plans       P  ON P.id = T.plan_id
        JOIN RateCategories C ON C.id = T.category_id
        WHERE P.name = ? AND C.name = ? AND Y.calendar_year = ?
        LIMIT 1;
        """,
        (plan_name, category_name, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No trend-rate found for plan={plan_name!r}, category={category_name!r}, year={year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Generic mathematical helper (useful)
# ---------------------------------------------------------------------------

def calculate_percentage_point_difference(later_rate: float, earlier_rate: float) -> float:
    """Return `later_rate − earlier_rate`, rounded to two decimals."""
    return round(later_rate - earlier_rate, 2)

# ---------------------------------------------------------------------------
# Macroeconomic context tools (distractors)
# ---------------------------------------------------------------------------

def list_available_indicators() -> List[str]:
    """Return the distinct set of macro-economic indicators stored in the DB."""
    cur = _get_connection().cursor()
    cur.execute("SELECT DISTINCT indicator FROM MacroeconomicIndicators ORDER BY indicator;")
    return [row[0] for row in cur.fetchall()]


def get_indicator_value(year: int, indicator: str) -> float:
    """Return the value of a macro-economic *indicator* for a given calendar year.
    This is **not** required for the target question but may distract an agent
    into following an irrelevant chain of reasoning.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT MI.value
        FROM MacroeconomicIndicators MI
        JOIN Years Y ON Y.id = MI.year_id
        WHERE Y.calendar_year = ? AND MI.indicator = ?
        LIMIT 1;
        """,
        (year, indicator),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Indicator {indicator!r} not found for year {year}.")
    return float(row[0])
