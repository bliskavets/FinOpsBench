import sqlite3
from typing import List, Optional, Tuple

"""
Augmented set of high-level tools that an agent can invoke when reasoning
about the repurchase-reserve scenario.  The tools purposely expose the
database in multiple logical hops rather than presenting a single direct
"give-me-the-answer" helper.  Several additional (distractor) helpers are
provided so that an agent must learn to select the right combination of
operations.

NOTE:  All helpers are read-only abstractions; no raw SQL or low-level DB
handles are exposed to the agent.
"""

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
#                           Internal helper
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None):
    """Return a *read-only* SQLite connection to the augmented database."""
    path = db_path or DB_PATH
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                           Core (multi-hop) tools
# ---------------------------------------------------------------------------

def search_metric_ids(name_query: str, *, db_path: Optional[str] = None) -> List[int]:
    """Return a list of metric_id values whose *name* contains the supplied
    substring (case-insensitive).
    Useful as a discovery step when the exact identifier is not yet known.
    """
    q = f"%{name_query.lower().strip()}%"
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_id FROM metrics WHERE name LIKE ?", (q,))
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_metric_name(metric_id: int, *, db_path: Optional[str] = None) -> str:
    """Return the canonical *name* for a given metric_id."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics WHERE metric_id = ?", (metric_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No metric with id {metric_id} found.")
        return row[0]


def get_metric_value(metric_id: int, year: int, *, db_path: Optional[str] = None) -> float:
    """Return the numeric *value* for the specified metric_id and year."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM metric_values
            WHERE metric_id = ? AND year = ?
            """,
            (metric_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value stored for metric_id {metric_id} in year {year}."
            )
        return float(row[0])


def compute_ratio(numerator: float, denominator: float, precision: int = 2) -> float:
    """Generic math helper: return *numerator / denominator* rounded."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; ratio undefined.")
    return round(numerator / denominator, precision)


# ---------------------------------------------------------------------------
#                           Supplementary / distractor tools
# ---------------------------------------------------------------------------

def list_metrics_by_category(category: str, *, db_path: Optional[str] = None) -> List[Tuple[int, str]]:
    """Return [(metric_id, name), ...] for a given *category* label."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT metric_id, name FROM metrics WHERE category = ?", (category,)
        )
        return cur.fetchall()


def top_metrics_for_year(year: int, n: int = 5, *, db_path: Optional[str] = None) -> List[Tuple[str, float]]:
    """Return the *n* metrics with the highest absolute values for the given year.
    Primarily a distractor; not needed to solve the main question.
    """
    sql = (
        """
        SELECT m.name, ABS(v.value) AS abs_val
        FROM metric_values v
        JOIN metrics m ON m.metric_id = v.metric_id
        WHERE v.year = ?
        ORDER BY abs_val DESC
        LIMIT ?
        """
    )
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(sql, (year, n))
        return cur.fetchall()


def compute_delta(metric_id: int, year_start: int, year_end: int, *, db_path: Optional[str] = None) -> float:
    """Return *value(year_end) – value(year_start)* for the specified metric.
    Another generic arithmetic helper.
    """
    v_start = get_metric_value(metric_id, year_start, db_path=db_path)
    v_end = get_metric_value(metric_id, year_end, db_path=db_path)
    return v_end - v_start
