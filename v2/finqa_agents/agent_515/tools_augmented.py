import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
Extended toolset for interacting with the augmented synthetic_finance.db
-------------------------------------------------------------------------
The database schema (see `synthetic_db_generator_augmented.py`) is richer than
in the minimal environment.  These tools provide *abstracted* access so that a
reasoning agent does **not** need to know SQL or the exact schema.  Some tools
are intentionally generic or supply partially-useful information to encourage
multi-hop reasoning.
"""

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

############################
# --- Internal helpers --- #
############################

def _connect():
    return sqlite3.connect(DB_PATH)


def _get_rating_id(cur, rating_category: str) -> int:
    cur.execute(
        "SELECT id FROM rating_category WHERE LOWER(name) = LOWER(?)", (rating_category,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown rating category: '{rating_category}'")
    return int(row[0])


def _get_metric_id(cur, metric_name: str) -> int:
    cur.execute(
        "SELECT id FROM exposure_metric WHERE metric_name = ?", (metric_name,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown metric name: '{metric_name}'")
    return int(row[0])

###############################
# --- Public tools (APIs) --- #
###############################

def list_rating_categories() -> List[str]:
    """Return the full list of rating buckets that exist in the database."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM rating_category ORDER BY id;")
        return [row[0] for row in cur.fetchall()]


def list_available_metrics() -> List[str]:
    """Return all exposure metrics (e.g., net_exposure, avg, peak, dre)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_name FROM exposure_metric ORDER BY id;")
        return [row[0] for row in cur.fetchall()]


def get_exposure_for_rating(
    rating_category: str, year: int, metric_name: str
) -> float:
    """
    Fetch a single exposure figure for the given (rating bucket, year, metric).
    Example:
        >>> get_exposure_for_rating("aaa/aaa to aa-/aa3", 2014, "net_exposure")
        19202.0
    """
    with _connect() as conn:
        cur = conn.cursor()
        rid = _get_rating_id(cur, rating_category)
        mid = _get_metric_id(cur, metric_name)
        cur.execute(
            """
            SELECT exposure FROM derivative_exposure
            WHERE rating_id = ? AND year = ? AND metric_id = ?
            """,
            (rid, year, mid),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No exposure found for ({rating_category}, {year}, {metric_name})."
            )
        return float(row[0])


def get_all_metric_exposures_for_rating(
    rating_category: str, year: int
) -> Dict[str, float]:
    """
    Return *all* metric exposures that exist for a single rating bucket in a
    given year. The result is a mapping {metric_name: exposure}.
    """
    with _connect() as conn:
        cur = conn.cursor()
        rid = _get_rating_id(cur, rating_category)
        cur.execute(
            """
            SELECT em.metric_name, de.exposure
            FROM derivative_exposure de
            JOIN exposure_metric em ON em.id = de.metric_id
            WHERE de.rating_id = ? AND de.year = ?
            """,
            (rid, year),
        )
        return {metric: float(exp) for metric, exp in cur.fetchall()}


def get_net_exposures_for_year(year: int) -> List[Tuple[str, float]]:
    """
    Return a list of (rating_category, net_exposure) tuples for the requested
    year.  The list is sorted by exposure DESC to make the output easier to
    read, but the ordering is *not* required for correctness.
    """
    with _connect() as conn:
        cur = conn.cursor()
        mid = _get_metric_id(cur, "net_exposure")
        cur.execute(
            """
            SELECT rc.name, de.exposure
            FROM derivative_exposure de
            JOIN rating_category rc ON rc.id = de.rating_id
            WHERE de.year = ? AND de.metric_id = ?
            ORDER BY de.exposure DESC
            """,
            (year, mid),
        )
        return [(name, float(exp)) for name, exp in cur.fetchall()]

###############################
#  Helper (but public) tool   #
###############################

def compute_rounded_ratio(numerator: float, denominator: float, decimals: int = 1) -> str:
    """
    Convenience helper for agents who prefer not to write arithmetic code in the
    conversation.  Returns the rounded ratio as a *string*.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; ratio undefined.")
    ratio = round(numerator / denominator, decimals)
    return str(ratio)
