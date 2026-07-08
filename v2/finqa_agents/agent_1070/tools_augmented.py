import sqlite3
from typing import List, Tuple, Union

"""
 tools_augmented.py
 ==================
 A richer – yet still *restricted* – set of helper functions that wrap the
 augmented SQLite schema built in *synthetic_db_generator_augmented.py*.

 These helpers are meant to be exposed to an LLM-based agent as atomic tools.  No
 arbitrary SQL is permitted; each function embodies a human-readable semantic
 that the agent must chain together to derive answers.  Several functions are
 purposely irrelevant for the target question so that an inattentive agent may
 follow dead-end paths.

 Design choices to ensure multi-hop reasoning
 -------------------------------------------
 1.  The core information (doors for The Americas in FY-2012 and worldwide
     total) is *not* returned by a single call.  At a minimum the agent has to
        a. Discover the valid continent name.
        b. Discover the relevant metric ("doors").
        c. Retrieve the continent-level value.
        d. Retrieve the worldwide total for the same metric & year.
        e. Call a third utility to convert raw numbers into a percentage.
 2.  Extra years, metrics and continents are present in the DB; companion tools
     expose those and can mislead.
"""

_DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _fetchall(sql: str, params: Tuple = ()) -> List[Tuple]:
    con = sqlite3.connect(_DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
    finally:
        con.close()
    return rows


def _fetchone(sql: str, params: Tuple = ()) -> Tuple:
    rows = _fetchall(sql, params)
    if not rows:
        raise ValueError("Query returned no data → SQL=%s params=%s" % (sql, params))
    return rows[0]

# ---------------------------------------------------------------------------
# Exposed TOOL FUNCTIONS
# ---------------------------------------------------------------------------

def list_all_continents() -> List[str]:
    """Return the list of *continent names* stored in the DB.

    Useful for an agent to learn the canonical spelling (e.g. "The Americas").
    """
    rows = _fetchall("SELECT name FROM continents ORDER BY name")
    return [r[0] for r in rows]


def list_metrics() -> List[str]:
    """Return distinct metric names available (e.g. doors, revenue)."""
    rows = _fetchall("SELECT DISTINCT metric_name FROM metrics ORDER BY metric_name")
    return [r[0] for r in rows]


def get_available_fiscal_years() -> List[int]:
    """Return fiscal years for which *any* metric data exists."""
    rows = _fetchall("SELECT DISTINCT fiscal_year FROM metrics ORDER BY fiscal_year")
    return [int(r[0]) for r in rows]


def get_metric_for_continent_and_year(continent: str, fiscal_year: int, metric: str) -> float:
    """Return *metric_value* for a given (continent, fiscal_year, metric_name).

    Example: get_metric_for_continent_and_year("The Americas", 2012, "doors")
             → 6587.0
    """
    sql = (
        """
        SELECT m.metric_value
        FROM metrics AS m
        JOIN continents AS c ON c.id = m.continent_id
        WHERE c.name = ?
          AND m.fiscal_year = ?
          AND m.metric_name = ?
        """
    )
    return float(_fetchone(sql, (continent, fiscal_year, metric))[0])


def get_worldwide_total_for_year(fiscal_year: int, metric: str) -> float:
    """Return *metric_value* from worldwide_totals for the given year & metric."""
    sql = """SELECT metric_value FROM worldwide_totals
             WHERE fiscal_year = ? AND metric_name = ?"""
    return float(_fetchone(sql, (fiscal_year, metric))[0])


def calculate_percentage(part: Union[int, float], whole: Union[int, float], *, decimals: int = 0) -> str:
    """Return *part / whole* expressed as a percentage string.

    Args:
        decimals: Number of decimal places to include.  Default 0 → rounds to
                  nearest integer.
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` must be non-zero to calculate percentage")
    pct = (part / whole) * 100.0
    if decimals == 0:
        pct = round(pct)
        return f"{int(pct)}%"
    else:
        format_str = f"{{pct:.{decimals}f}}%"
        return format_str.format(pct=pct)

# ---------------------------------------------------------------------------
# Distractor / enrichment tools (not required for the correct plan)
# ---------------------------------------------------------------------------

def compare_metric_between_years(continent: str, metric: str, year_1: int, year_2: int) -> float:
    """Return the *absolute difference* of a metric for a continent between two years.

    Potentially useful for analytic explorations but irrelevant to the target
    question.  Can entice an agent into a tangent.
    """
    v1 = get_metric_for_continent_and_year(continent, year_1, metric)
    v2 = get_metric_for_continent_and_year(continent, year_2, metric)
    return v2 - v1


def get_metric_for_year_across_continents(fiscal_year: int, metric: str) -> List[Tuple[str, float]]:
    """Return (continent_name, value) for *all* continents for the given year/metric.

    This produces extra data that the agent needs to sift through, further
    increasing the search space.
    """
    sql = (
        """
        SELECT c.name, m.metric_value
        FROM metrics AS m
        JOIN continents AS c ON c.id = m.continent_id
        WHERE m.fiscal_year = ? AND m.metric_name = ?
        ORDER BY c.name
        """
    )
    return [(row[0], float(row[1])) for row in _fetchall(sql, (fiscal_year, metric))]
