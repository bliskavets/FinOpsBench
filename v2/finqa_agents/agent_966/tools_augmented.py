import sqlite3
from typing import List, Tuple, Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# INTERNAL HELPERS (not intended to be called by the agent directly)
# ---------------------------------------------------------------------------

def _connect():
    """Return a connection / cursor pair to the synthetic DB."""
    conn = sqlite3.connect(DB_PATH)
    return conn, conn.cursor()


def _get_segment_id(segment_name: str) -> int:
    """Translate a human-readable segment name into its numeric identifier."""
    conn, cur = _connect()
    cur.execute("SELECT segment_id FROM segments WHERE LOWER(segment_name) = LOWER(?)", (segment_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown segment name: {segment_name}")
    return int(row[0])


def _fetch_single_value(segment_id: int, year: int, metric: str) -> Union[float, None]:
    """Low-level helper that returns a single metric value or None."""
    conn, cur = _connect()
    cur.execute(
        """
        SELECT amount
          FROM segment_financials
         WHERE segment_id = ? AND year = ? AND metric = ?
        """,
        (segment_id, year, metric),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (exposed to the agent)
# ---------------------------------------------------------------------------

def list_available_segments() -> List[str]:
    """Return a list of all segment names present in the database."""
    conn, cur = _connect()
    cur.execute("SELECT segment_name FROM segments ORDER BY segment_name")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def list_metrics_for_segment(segment_name: str) -> List[str]:
    """Return distinct metric names stored for the given segment."""
    seg_id = _get_segment_id(segment_name)
    conn, cur = _connect()
    cur.execute(
        """
        SELECT DISTINCT metric
          FROM segment_financials
         WHERE segment_id = ?
         ORDER BY metric
        """,
        (seg_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_metric_value(segment_name: str, year: int, metric_name: str) -> float:
    """
    Fetch the numeric value (in millions) for the requested metric / segment / year.

    Example usage:
        get_metric_value("Consolidated", 2013, "net_income") -> 132.8
    """
    seg_id = _get_segment_id(segment_name)
    value = _fetch_single_value(seg_id, year, metric_name)
    if value is None:
        raise ValueError(
            f"No data for metric '{metric_name}' in segment '{segment_name}' for year {year}"
        )
    return value

# ---------------------------------------------------------------------------
# NUMERIC UTILITIES (domain-agnostic helpers)
# ---------------------------------------------------------------------------

def add_numbers(a: float, b: float) -> float:
    """Return the arithmetic sum a + b."""
    return a + b


def calculate_percentage(numerator: float, denominator: float) -> float:
    """Return (numerator / denominator) * 100 expressed as a percentage."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero in percentage calculation")
    return (numerator / denominator) * 100

# ---------------------------------------------------------------------------
# DISTRACTOR / NOISE TOOLS (not required for the optimal plan)
# ---------------------------------------------------------------------------

def get_random_financial_fact(segment_name: str, year: int) -> str:
    """A playful tool that returns a randomly chosen metric and its value.
    It is *not* useful for the primary task but is provided as noise.
    """
    import random

    metrics = list_metrics_for_segment(segment_name)
    if not metrics:
        raise ValueError("No metrics found for the specified segment")
    choice = random.choice(metrics)
    val = get_metric_value(segment_name, year, choice)
    return f"Did you know? In {year}, segment '{segment_name}' recorded {choice} of {val} million."
