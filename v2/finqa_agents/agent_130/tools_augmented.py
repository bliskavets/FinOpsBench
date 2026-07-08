"""tools_augmented.py – Abstractions on top of the *augmented* synthetic_finance.db

These tools purposefully expose only high-level, domain–centric operations – never raw
SQL.  An agent must chain several of them to obtain the figures required for the final
answer (growth rate in 2009 of the weighted-average fair value of options granted).
"""

import sqlite3
from typing import Dict, List, Tuple

_DB_PATH = "synthetic_finance.db"  # default location written by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite database."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tool functions exposed to the agent
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[Tuple[str, str]]:
    """Return a list of available metrics as (metric_id, description) tuples sorted by metric_id."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT metric_id, description FROM metrics ORDER BY metric_id;")
        return [(row[0], row[1]) for row in cur.fetchall()]
    finally:
        conn.close()


def find_metric_ids_by_keyword(keyword: str) -> List[str]:
    """Search metric *descriptions* that contain the given keyword (case-insensitive).

    Parameters
    ----------
    keyword : str
        A fragment to search for inside the description column (e.g., "fair value").

    Returns
    -------
    List[str]
        All matching metric_ids (could be empty).
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        like_param = f"%{keyword.lower()}%"
        cur.execute(
            "SELECT metric_id FROM metrics WHERE LOWER(description) LIKE ? ORDER BY metric_id;",
            (like_param,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_metric_value(metric_id: str, year: int) -> float:
    """Return the numeric value stored for (metric_id, year).

    Raises KeyError if the pair does not exist.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM option_metrics WHERE metric_id = ? AND year = ?;",
            (metric_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"No entry found for metric '{metric_id}' in year {year}.")
        return float(row[0])
    finally:
        conn.close()


def get_metric_series(metric_id: str, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a dict of {year: value} for all years in the inclusive range that have data."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year, value
            FROM option_metrics
            WHERE metric_id = ? AND year BETWEEN ? AND ?
            ORDER BY year;
            """,
            (metric_id, start_year, end_year),
        )
        return {int(year): float(val) for year, val in cur.fetchall()}
    finally:
        conn.close()


def calculate_growth_rate(current_value: float, previous_value: float) -> float:
    """Return percentage growth from *previous_value* to *current_value*, rounded to 1 decimal."""
    if previous_value == 0:
        raise ZeroDivisionError("Previous value is zero; cannot compute growth rate.")
    rate = (current_value - previous_value) / previous_value * 100
    return round(rate, 1)


def compute_year_over_year_growth(metric_id: str, year: int) -> float:
    """Convenience wrapper that fetches the values for *year-1* and *year* then returns the growth.

    This illustrates another path to the answer but is *not* required by the core plan.
    """
    curr = get_metric_value(metric_id, year)
    prev = get_metric_value(metric_id, year - 1)
    return calculate_growth_rate(curr, prev)


def get_metric_description(metric_id: str) -> str:
    """Return the human-readable description for a given metric_id."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT description FROM metrics WHERE metric_id = ?;", (metric_id,))
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"Unknown metric_id '{metric_id}'.")
        return str(row[0])
    finally:
        conn.close()

# ------------------------ Distractor / auxiliary tools -----------------------

def get_average_metric_value(metric_id: str, start_year: int, end_year: int) -> float:
    """Return the arithmetic mean of *metric_id* over the inclusive year range.

    Included as a potential distractor; not needed for the correct solution.
    """
    series = get_metric_series(metric_id, start_year, end_year)
    if not series:
        raise KeyError("No data in requested range.")
    return round(sum(series.values()) / len(series), 2)


def get_year_with_max_value(metric_id: str, start_year: int, end_year: int) -> int:
    """Return the year whose value of *metric_id* is maximal within the range.

    Also a distractor tool.
    """
    series = get_metric_series(metric_id, start_year, end_year)
    if not series:
        raise KeyError("No data in requested range.")
    return max(series, key=series.get)
