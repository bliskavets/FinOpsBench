import sqlite3
from typing import Any, List, Tuple

"""
High-level tool abstractions for the AUGMENTED synthetic finance database.
An agent cannot query SQL directly; it must rely on the helper functions
below.  Only a subset of these helpers is actually required to solve the
current task, the remainder are included as purposeful distractions.
"""

_DB_PATH = "synthetic_finance.db"  # default location for the augmented DB

########################### internal helpers #################################

def _run_query(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Internal lightweight read-only SQL executor."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
#                              DISCOVERY TOOLS                                #
###############################################################################

def list_all_metrics() -> List[str]:
    """Return all distinct financial metrics stored in the DB (alphabetically)."""
    rows = _run_query("SELECT DISTINCT metric FROM annual_financials ORDER BY metric")
    return [r[0] for r in rows]


def list_available_yoy_pairs(metric: str) -> List[Tuple[int, int]]:
    """Return every (year_from, year_to) pair with a YoY change for *metric*."""
    rows = _run_query(
        """
        SELECT year_from, year_to
        FROM yoy_changes
        WHERE metric = ?
        ORDER BY year_from, year_to
        """,
        (metric,),
    )
    return [(int(r[0]), int(r[1])) for r in rows]

###############################################################################
#                          INFORMATION RETRIEVAL TOOLS                         #
###############################################################################

def get_yoy_change(metric: str, year_from: int, year_to: int) -> float:
    """Return the year-over-year change (in millions USD) for *metric*.

    Positive numbers represent an increase, negative numbers a decrease.
    Example: ``get_yoy_change("net_income", 2015, 2016) -> 3.9``.
    """
    rows = _run_query(
        """
        SELECT change_million
        FROM yoy_changes
        WHERE metric = ? AND year_from = ? AND year_to = ?
        """,
        (metric, year_from, year_to),
    )
    if not rows:
        raise ValueError(f"No YoY change stored for {metric} {year_from}->{year_to}.")
    return float(rows[0][0])


def get_annual_value(metric: str, year: int) -> float:
    """Return the annual value of *metric* for *year* (in millions USD)."""
    rows = _run_query(
        """SELECT value_million FROM annual_financials WHERE metric = ? AND year = ?""",
        (metric, year),
    )
    if not rows:
        raise ValueError(f"No annual value for {metric} in {year}.")
    return float(rows[0][0])


###############################################################################
#                             COMPUTATION TOOLS                                #
###############################################################################

def compute_percentage(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Compute *numerator / denominator* as a percentage string.

    If *round_to_int* is True the value is rounded to the nearest whole number.
    Example: ``compute_percentage(13.9, 3.9) -> '356%'``.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentages.")
    pct = (numerator / denominator) * 100
    pct_rounded = round(pct) if round_to_int else pct
    return f"{pct_rounded}%"

###############################################################################
#                        OPTIONAL / DISTRACTION TOOLS                          #
###############################################################################

def get_quarterly_values(metric: str, year: int) -> List[float]:
    """Return the list of 4 quarterly values (in millions USD) for *metric*/*year*."""
    rows = _run_query(
        """
        SELECT value_million FROM quarterly_financials
        WHERE metric = ? AND year = ?
        ORDER BY quarter
        """,
        (metric, year),
    )
    if len(rows) != 4:
        raise ValueError("Expected exactly 4 quarterly entries.")
    return [float(r[0]) for r in rows]


def describe_yoy_change(metric: str, year_from: int, year_to: int) -> str:
    """Human-readable sentence describing the YoY change (acts as a distraction)."""
    change = get_yoy_change(metric, year_from, year_to)
    direction = "increased" if change >= 0 else "decreased"
    return (
        f"{metric.replace('_', ' ').title()} {direction} by $ {abs(change):.1f} million "
        f"from {year_from} to {year_to}."
    )