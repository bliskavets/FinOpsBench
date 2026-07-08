import sqlite3
from typing import List, Union

"""
Augmented tools for interacting with the richer synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The schema (recap):
    years(id, year)
    segments(id, segment_name)
    metric_categories(id, name)
    metrics(id, category_id, metric_code, metric_name)
    metric_values(id, metric_id, year_id, segment_id, value_percent)

These helper functions deliberately expose *only* high-level abstractions so that
an agent cannot query the database directly and must reason through several
function calls to obtain the answer.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Core, generally useful helpers
# ---------------------------------------------------------------------------

def _get_conn():
    """Open a read-only connection to the SQLite DB (auto-closes via context)."""
    # For plain sqlite3 the URI trick is needed for read-only; here we allow r/w
    return sqlite3.connect(DB_PATH)


def list_segments() -> List[str]:
    """Return all segment names available in the database (e.g. 'Consolidated')."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT segment_name FROM segments ORDER BY segment_name")
        return [row[0] for row in cur.fetchall()]


def list_metric_categories() -> List[str]:
    """Return a list of high-level metric category names (Liquidity, Leverage…)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metric_categories ORDER BY name")
        return [r[0] for r in cur.fetchall()]


def list_metrics_in_category(category_name: str) -> List[str]:
    """Given a category (case-insensitive) return readable metric names inside it."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT m.metric_name
            FROM metrics m
            JOIN metric_categories c ON m.category_id = c.id
            WHERE LOWER(c.name) = LOWER(?)
            ORDER BY m.metric_name
            """,
            (category_name,),
        )
        return [r[0] for r in cur.fetchall()]

# ---------------------------------------------------------------------------
# Metric discovery & retrieval
# ---------------------------------------------------------------------------

def find_metric_code(metric_name_snippet: str) -> str:
    """Return *one* metric_code whose metric_name contains the given snippet.

    The search is case-insensitive and uses SQL LIKE '%snippet%'. If multiple
    matches exist, the first (alphabetically by metric_name) is returned.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        like = f"%{metric_name_snippet.lower()}%"
        cur.execute(
            """
            SELECT metric_code
            FROM metrics
            WHERE LOWER(metric_name) LIKE ?
            ORDER BY metric_name
            LIMIT 1
            """,
            (like,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No metric found whose name contains snippet '{metric_name_snippet}'."
            )
        return row[0]


def get_metric_value(metric_code: str, year: int, segment_name: str = "Consolidated") -> float:
    """Retrieve a percentage value for a given metric code, year & segment.

    Parameters
    ----------
    metric_code     : the machine-friendly code, e.g. 'cash_to_debt_ratio'
    year            : fiscal year, e.g. 2006
    segment_name    : segment label; default 'Consolidated'.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM metrics WHERE metric_code = ?", (metric_code,))
        metric_row = cur.fetchone()
        if metric_row is None:
            raise ValueError(f"Metric code '{metric_code}' not found.")
        metric_id = metric_row[0]

        cur.execute("SELECT id FROM years WHERE year = ?", (year,))
        year_row = cur.fetchone()
        if year_row is None:
            raise ValueError(f"Year {year} not present in DB.")
        year_id = year_row[0]

        cur.execute(
            "SELECT id FROM segments WHERE segment_name = ?",
            (segment_name,),
        )
        seg_row = cur.fetchone()
        if seg_row is None:
            raise ValueError(f"Segment '{segment_name}' not recognised.")
        segment_id = seg_row[0]

        cur.execute(
            """
            SELECT value_percent
            FROM metric_values
            WHERE metric_id  = ?
              AND year_id    = ?
              AND segment_id = ?
            """,
            (metric_id, year_id, segment_id),
        )
        value_row = cur.fetchone()
        if value_row is None:
            raise ValueError(
                f"No value found for metric '{metric_code}' in year {year} for segment '{segment_name}'."
            )
        return float(value_row[0])

# ---------------------------------------------------------------------------
# Light numeric helpers
# ---------------------------------------------------------------------------

def percentage_point_change(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Return rounded difference (new − old) to one decimal place."""
    return round(float(new_value) - float(old_value), 1)


# ---------------------------------------------------------------------------
# Some intentionally distracting helpers (not needed for the answer)
# ---------------------------------------------------------------------------

def get_random_metric(year: int) -> dict:  # pragma: no cover
    """Return a random metric (code, value, segment) for the given year.
    Purely for noise creation – not required for the correct solution."""
    import random

    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT m.metric_code, s.segment_name, v.value_percent
            FROM metric_values v
            JOIN metrics m   ON v.metric_id  = m.id
            JOIN years   y   ON v.year_id    = y.id AND y.year = ?
            JOIN segments s  ON v.segment_id = s.id
            ORDER BY RANDOM()
            LIMIT 1
            """,
            (year,),
        )
        row = cur.fetchone()
        return {
            "metric_code": row[0],
            "segment": row[1],
            "value_percent": row[2],
        } if row else {}