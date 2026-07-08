import sqlite3
from typing import List, Tuple, Dict

DB_PATH = "synthetic_finance.db"  # Path expected by the DB generator

# -----------------------------------------------------------------------------
# INTERNAL HELPERS (not exposed as tools)
# -----------------------------------------------------------------------------

def _query_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run *query* and return *all* rows (utility)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _query_one(query: str, params: Tuple = ()):
    """Run *query* and fetch a single value (utility)."""
    res = _query_all(query, params)
    return res[0][0] if res else None


# -----------------------------------------------------------------------------
# TOOL DEFINITIONS – the functions below are visible to the agent
# -----------------------------------------------------------------------------


def list_metric_groups() -> List[str]:
    """
    Return a list of *metric group* names available in the database.
    A *metric group* aggregates a family of related metrics.  For example,
    the metrics "equity securities ᐟ corporate" and "equity securities ᐟ real estate"
    are both part of the group "equity securities".
    """
    rows = _query_all("SELECT DISTINCT group_name FROM metrics ORDER BY group_name")
    return [r[0] for r in rows]


def list_equity_submetric_names() -> List[str]:
    """
    Return the names of all *sub-metrics* that belong to the metric group
    "equity securities".  Example values include
    "equity securities ᐟ corporate" and "equity securities ᐟ real estate".
    """
    rows = _query_all(
        "SELECT name FROM metrics WHERE group_name = ? ORDER BY name", ("equity securities",)
    )
    return [r[0] for r in rows]


def list_years_for_segment_equity(segment_name: str) -> List[int]:
    """
    For a given *segment_name* (e.g. "investing & lending"), return the calendar
    years for which the segment reports *any* earnings that belong to the group
    "equity securities".  Years are sorted ascending.
    """
    query = (
        "SELECT DISTINCT cy.year "
        "FROM earnings e "
        "JOIN segments s  ON s.id = e.segment_id "
        "JOIN metrics  m  ON m.id = e.metric_id "
        "JOIN calendar_years cy ON cy.id = e.year_id "
        "WHERE s.name = ? AND m.group_name = ? "
        "ORDER BY cy.year"
    )
    rows = _query_all(query, (segment_name, "equity securities"))
    return [r[0] for r in rows]


def get_earnings_for_segment_metric_year(segment_name: str, metric_name: str, year: int) -> int:
    """
    Return the *amount* (in millions USD) recorded for the specified
    (*segment_name*, *metric_name*, *year*).  If no row exists, raise an error.
    """
    query = (
        "SELECT e.amount "
        "FROM earnings e "
        "JOIN segments s  ON s.id = e.segment_id "
        "JOIN metrics  m  ON m.id = e.metric_id "
        "JOIN calendar_years cy ON cy.id = e.year_id "
        "WHERE s.name = ? AND m.name = ? AND cy.year = ?"
    )
    value = _query_one(query, (segment_name, metric_name, year))
    if value is None:
        raise ValueError(
            f"No earnings found for segment='{segment_name}', metric='{metric_name}', year={year}"
        )
    return int(value)


def sum_numbers(values: List[int]) -> int:
    """Return the arithmetic sum of the integer list *values*."""
    return sum(values)


def max_of_list(values: List[int]) -> int:
    """Return the maximum value contained in *values*.  Error if list is empty."""
    if not values:
        raise ValueError("Cannot compute max of an empty list")
    return max(values)


# -----------------------------------------------------------------------------
# DISTRACTOR / GENERIC TOOLS (may mislead a poorly-planned agent)
# -----------------------------------------------------------------------------


def get_operating_expenses_for_segment_year(segment_name: str, year: int) -> int:
    """
    Return the *operating expenses* (in millions USD) for the given segment and year.
    This tool is *irrelevant* for the question at hand but could tempt the
    agent to take a wrong branch in its reasoning.
    """
    return get_earnings_for_segment_metric_year(segment_name, "operating expenses", year)
