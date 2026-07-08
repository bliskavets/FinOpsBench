import sqlite3
from typing import List, Union

"""
Augmented Tool Layer
--------------------
These tools sit on top of the richer schema created by
`synthetic_db_generator_augmented.py`.  They deliberately require the caller to
chain several functions together in order to reach the final answer (net margin
for 2013 Q2).  No direct SQL access is provided – the agent must orchestrate
calls to these abstractions.

Database schema recap (core pieces):
    quarters(quarter_id, year, quarter, start_date, end_date)
    metric_definitions(metric_code, metric_name, category)
    income_metrics(quarter_id, metric_code, value)
"""

_DB_FILE = "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exported as tools)
###############################################################################

def _open_conn():
    return sqlite3.connect(_DB_FILE)

###############################################################################
# TOOLS exposed to the agent
###############################################################################

def lookup_quarter_id(year: int, quarter: int) -> int:
    """Return the surrogate *quarter_id* that represents the given fiscal
    *year* and *quarter* (1-4).  Raises if the quarter is not present.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT quarter_id FROM quarters WHERE year = ? AND quarter = ?",
            (year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry for year={year} quarter={quarter} in quarters table.")
        return int(row[0])
    finally:
        conn.close()


def translate_metric_name_to_code(metric_name: str) -> str:
    """Convert a human-readable metric name to its internal *metric_code*.
    Case-insensitive.  Example:  "Operating Income" ➜ "OP_INC".
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT metric_code FROM metric_definitions WHERE lower(metric_name) = lower(?)",
            (metric_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric name '{metric_name}' not found in metric_definitions.")
        return row[0]
    finally:
        conn.close()


def get_metric_value(metric_code: str, quarter_id: int) -> float:
    """Fetch the numeric *value* for a given *metric_code* and *quarter_id*.
    Returns the value as a float.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM   income_metrics
            WHERE  metric_code = ?
            AND    quarter_id  = ?
            """,
            (metric_code, quarter_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value for metric_code='{metric_code}' quarter_id={quarter_id}.")
        return float(row[0])
    finally:
        conn.close()


def compute_percentage(numerator: Union[int, float], denominator: Union[int, float], decimals: int = 1) -> str:
    """Return *numerator / denominator* expressed as a percentage string rounded
    to *decimals* places.  Example -> "6.9%"""""""""""" """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    pct = float(numerator) / float(denominator) * 100
    return f"{round(pct, decimals)}%"

###############################################################################
# Additional / distractor tools – not strictly necessary to solve the target
# task but increase action-space branching.
###############################################################################

def list_all_metrics() -> List[str]:
    """Return a list of every *metric_code* known in the database."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT metric_code FROM metric_definitions ORDER BY metric_code")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_metrics_by_category(category: str) -> List[str]:
    """Return metric_codes that belong to a given *category* (case-insensitive)."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT metric_code FROM metric_definitions WHERE lower(category)=lower(?)",
            (category,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()