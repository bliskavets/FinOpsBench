import sqlite3
from typing import List, Optional, Tuple

"""
Augmented tools for interacting (indirectly) with the synthetic_finance.db
produced by synthetic_db_generator_augmented.py

The philosophy is the same as for the minimal tools, but we deliberately break
functionality into smaller, composable pieces so that a reasoning agent has to
chain multiple tool calls to arrive at the final answer.

Key ideas:
1.   Segments can be addressed by many aliases – an agent first needs to
     resolve the alias to the canonical segment *name*.
2.   Generic metric-retrieval API forces the agent to explicitly specify both
     the metric and the segment when asking for a number.
3.   A standalone arithmetic helper makes numeric derivations another tool
     call rather than doing the math mentally.
4.   Extra discovery helpers (list_* functions) & decoy helpers are included to
     increase the branching factor of the search space.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal – *not* meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _open_db():
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Segment-related helpers
# ---------------------------------------------------------------------------

def list_available_segments() -> List[str]:
    """Return a list of all canonical business segment names present in the DB."""
    conn = _open_db()
    cur = conn.cursor()
    cur.execute("SELECT name FROM segments ORDER BY name;")
    result = [row[0] for row in cur.fetchall()]
    conn.close()
    return result


def resolve_segment_alias(alias: str) -> Optional[str]:
    """Translate a human alias (e.g. "tps") into the canonical segment name.

    Args:
        alias (str): Any alias/string that may refer to a business segment.

    Returns:
        str | None: Canonical segment name if found, else ``None``.
    """
    conn = _open_db()
    cur = conn.cursor()
    # First try an exact match against the canonical names
    cur.execute("SELECT name FROM segments WHERE name = ?;", (alias,))
    row = cur.fetchone()
    if row:
        conn.close()
        return row[0]

    # Fallback to alias table
    cur.execute(
        """
        SELECT s.name
          FROM segment_aliases a
          JOIN segments s USING(segment_id)
         WHERE a.alias = ?;
        """,
        (alias,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Metric-related helpers
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return all metric names stored in the DB (e.g. revenue, operating_income)."""
    conn = _open_db()
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name;")
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


# ---------------------------------------------------------------------------
# Core financial fact retrieval
# ---------------------------------------------------------------------------

def get_financial_metric(segment: str, metric: str, year: int) -> Optional[float]:
    """Retrieve a *single* numeric value from the DB.

    Args:
        segment (str): Canonical segment name (must match ``segments.name``)
        metric  (str): Metric name (must match ``metrics.name``)
        year    (int): Fiscal year of interest.

    Returns:
        float | None: The value if the triplet exists, else ``None``.
    """
    conn = _open_db()
    cur = conn.cursor()
    cur.execute("SELECT segment_id FROM segments WHERE name = ?;", (segment,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None
    segment_id = row[0]

    cur.execute("SELECT metric_id FROM metrics WHERE name = ?;", (metric,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None
    metric_id = row[0]

    cur.execute(
        """
        SELECT value
          FROM financial_results
         WHERE segment_id = ? AND metric_id = ? AND year = ?;
        """,
        (segment_id, metric_id, year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Arithmetic helpers
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: float, old_value: float, digits: int = 0) -> str:
    """Compute percentage change and format with a % sign (e.g. "145%")."""
    if old_value == 0:
        raise ValueError("old_value is zero – cannot compute percentage change")
    pct = round((new_value - old_value) / old_value * 100, digits)
    if digits == 0:
        return f"{int(pct)}%"
    return f"{pct:.{digits}f}%"

# ---------------------------------------------------------------------------
# Decoy / noise helpers (to increase search space, not needed for the answer)
# ---------------------------------------------------------------------------

def get_random_metric_value(year: int) -> Tuple[str, str, float]:
    """Return a random (segment, metric, value) triple for the supplied year.

    This is purely for distraction and is NOT required to solve the task.
    """
    import random
    conn = _open_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT s.name, m.name, f.value
          FROM financial_results f
          JOIN segments s  ON s.segment_id = f.segment_id
          JOIN metrics  m ON m.metric_id  = f.metric_id
         WHERE year = ?;
        """,
        (year,),
    )
    rows = cur.fetchall()
    conn.close()
    if not rows:
        raise ValueError("No data for requested year")
    return random.choice(rows)
