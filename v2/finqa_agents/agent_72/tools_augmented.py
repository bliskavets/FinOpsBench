import sqlite3
from typing import List, Dict, Optional

"""
Tools for interacting with the *augmented* synthetic_finance.db database.
The underlying schema is fully-normalised (see synthetic_db_generator_augmented.py)
so each helper has to resolve foreign-keys under the hood.  Agents, however,
only see the high-level interfaces declared below – they never have to write
SQL themselves.

Available public tools (documented via docstrings):
    • list_available_segments() -> List[str]
    • get_metric_value(segment_code: str, metric_name: str, year: int) -> float
    • get_operating_profit(segment_code: str, year: int) -> float
    • compute_growth_rate(current_value: float, previous_value: float) -> str
    • get_net_sales(segment_code: str, year: int) -> float            (distractor)
    • get_research_expense(segment_code: str, year: int) -> float      (distractor)
    • get_metric_time_series(segment_code: str, metric_name: str) -> Dict[int, float] (distractor)
"""

DB_PATH = "synthetic_finance.db"  # generator always writes to this filename

############################
# Internal low-level helpers
############################


def _open():
    return sqlite3.connect(DB_PATH)


def _get_segment_id(conn: sqlite3.Connection, code: str) -> Optional[int]:
    cur = conn.execute("SELECT id FROM segments WHERE code = ?;", (code,))
    row = cur.fetchone()
    return None if row is None else row[0]


def _get_metric_id(conn: sqlite3.Connection, name: str) -> Optional[int]:
    cur = conn.execute("SELECT id FROM metrics WHERE name = ?;", (name,))
    row = cur.fetchone()
    return None if row is None else row[0]


def _query_value(segment_code: str, metric_name: str, year: int) -> Optional[float]:
    conn = _open()
    try:
        seg_id = _get_segment_id(conn, segment_code)
        met_id = _get_metric_id(conn, metric_name)
        if seg_id is None or met_id is None:
            return None
        cur = conn.execute(
            """
            SELECT value
              FROM finance_values
             WHERE segment_id = ? AND metric_id = ? AND year = ?;""",
            (seg_id, met_id, year),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])
    finally:
        conn.close()

#########################
# Public-facing tool APIs
#########################


def list_available_segments() -> List[str]:
    """Return a list of all segment codes present in the database.  Primarily a
    convenience/distractor API – not necessary for answering the given
    question.
    """
    conn = _open()
    try:
        cur = conn.execute("SELECT code FROM segments ORDER BY code;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_metric_value(segment_code: str, metric_name: str, year: int) -> float:
    """Generic accessor returning the *value* of a given metric for a segment and
    fiscal year.

    Example:
        profit_2012 = get_metric_value("MST", "operating_profit", 2012)
    """
    value = _query_value(segment_code, metric_name, year)
    if value is None:
        raise ValueError(
            f"No entry for metric '{metric_name}' – segment '{segment_code}', year {year}"
        )
    return value


def get_operating_profit(segment_code: str, year: int) -> float:
    """Specialised convenience wrapper, equivalent to
        get_metric_value(segment_code, "operating_profit", year).
    """
    return get_metric_value(segment_code, "operating_profit", year)


def compute_growth_rate(current_value: float, previous_value: float) -> str:
    """Return the YoY growth rate between *previous_value* and *current_value* as
    a percentage string rounded to one decimal place – ex: "14.3%".
    """
    if previous_value == 0:
        raise ValueError("previous_value cannot be zero when calculating growth rate")
    pct = (current_value - previous_value) / previous_value * 100.0
    return f"{round(pct, 1)}%"

#########################
# Additional distractors #
#########################


def get_net_sales(segment_code: str, year: int) -> float:
    """Return net sales for the requested segment/year (not necessary for the
    target task)."""
    return get_metric_value(segment_code, "net_sales", year)


def get_research_expense(segment_code: str, year: int) -> float:
    """Return R&D expense – completely irrelevant to the question but included to
    mislead overly greedy agents."""
    return get_metric_value(segment_code, "research_expense", year)


def get_metric_time_series(segment_code: str, metric_name: str) -> Dict[int, float]:
    """Return a mapping of year → value for the entire time series of *metric_name*
    for the chosen segment.  Can be handy, but is a distraction for this
    particular evaluation.
    """
    conn = _open()
    try:
        seg_id = _get_segment_id(conn, segment_code)
        met_id = _get_metric_id(conn, metric_name)
        if seg_id is None or met_id is None:
            raise ValueError("Unknown segment_code or metric_name provided")
        cur = conn.execute(
            """
            SELECT year, value
              FROM finance_values
             WHERE segment_id = ? AND metric_id = ?
             ORDER BY year;""",
            (seg_id, met_id),
        )
        return {int(year): float(val) for year, val in cur.fetchall()}
    finally:
        conn.close()