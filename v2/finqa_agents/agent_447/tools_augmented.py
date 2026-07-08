import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple, Dict

"""
Augmented tools module
======================
These helper functions expose a *restricted* and *human-readable* interface on
 top of the `synthetic_finance.db` SQLite database produced by
 `synthetic_db_generator_augmented.py`.

The API purposefully breaks the retrieval task into multiple hops so that an
 agent must chain calls to arrive at the final answer.
"""

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[Path] = None):
    """Return a *read-only* SQLite connection (private helper)."""
    path = db_path or _DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {path.absolute()} — run the generator first."
        )
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tools – these are the functions an agent can invoke
# ---------------------------------------------------------------------------

def list_metrics_by_category(category_name: str) -> List[str]:
    """Return *all* metric names that belong to a given risk/LIQ category.

    Example
    -------
    >>> list_metrics_by_category("credit-risk")
    ['avg_exposure_three_year', 'derivative_receivables_net_all_collateral', ...]
    """
    query = """
        SELECT m.name
        FROM metrics AS m
        JOIN categories AS c ON m.category_id = c.id
        WHERE c.name = ?
        ORDER BY m.name
    """
    with _get_connection() as conn:
        rows = conn.execute(query, (category_name,)).fetchall()
    return [row[0] for row in rows]


def fetch_metric_id(metric_name: str) -> int:
    """Given a *metric name*, return its unique numeric identifier."""
    query = "SELECT id FROM metrics WHERE name = ?"
    with _get_connection() as conn:
        row = conn.execute(query, (metric_name,)).fetchone()
    if row is None:
        raise ValueError(f"No metric named '{metric_name}' found.")
    return int(row[0])


def fetch_value_by_id(metric_id: int, year: int) -> float:
    """Return the `amount_billion` for the specified (metric_id, year)."""
    query = """
        SELECT amount_billion
        FROM metric_values
        WHERE metric_id = ? AND year = ?
    """
    with _get_connection() as conn:
        row = conn.execute(query, (metric_id, year)).fetchone()
    if row is None:
        raise ValueError(
            f"No value found for metric_id={metric_id} in year {year}."
        )
    return float(row[0])


def compute_percentage(numerator: float, denominator: float) -> str:
    """Return *numerator as a percent of denominator*, rounded to a whole %.

    The return value is formatted like "72%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; percentage undefined.")
    pct = round(numerator / denominator * 100)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Convenience / distractor tools (not needed for the correct path)
# ---------------------------------------------------------------------------

def get_metric_description(metric_name: str) -> str:
    """Return the human description for a metric (may be a distractor)."""
    query = "SELECT description FROM metrics WHERE name = ?"
    with _get_connection() as conn:
        row = conn.execute(query, (metric_name,)).fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found.")
    return str(row[0])


def list_all_categories() -> List[str]:
    """Return the list of every category present in the database."""
    with _get_connection() as conn:
        rows = conn.execute("SELECT name FROM categories ORDER BY name").fetchall()
    return [row[0] for row in rows]


# A more direct but *distracting* helper that returns peak exposure (irrelevant)

def get_peak_exposure(year: int) -> float:
    """Return the *peak exposure* in billions for a given year (distractor)."""
    peak_id = fetch_metric_id("peak_exposure")
    return fetch_value_by_id(peak_id, year)
