"""tools_augmented.py

Augmented toolset that sits on top of the more granular, event-level
synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.
All tools are **read-only abstractions** – no raw SQL access is exposed
externally.  The toolkit intentionally contains both relevant and
distractor utilities so that an agent must identify the right
combination of calls to solve the task.
"""

from typing import List, Optional
import sqlite3

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default location – can be overridden

def _ro_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection to *db_path* (or default)."""
    path = db_path or _DB_PATH
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Catastrophe-loss-related tools (main path)
# ---------------------------------------------------------------------------

def get_event_losses(year: int, db_path: Optional[str] = None) -> List[float]:
    """Return *all* pre-tax catastrophe-loss amounts (USD millions) incurred
    in *year* on a per-event basis.

    Example
    -------
    >>> get_event_losses(2014)
    [20.2, 42.0]
    """
    with _ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT pre_tax_loss FROM catastrophe_events
            WHERE year = ?
            ORDER BY event_id
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [float(r[0]) for r in rows]

def sum_values(values: List[float], precision: int = 2) -> float:
    """Return *sum(values)* rounded to *precision* decimal places."""
    return round(sum(values), precision)

def get_annual_pre_tax_loss(year: int, db_path: Optional[str] = None) -> float:
    """Directly fetch the total pre-tax catastrophe loss for *year* from the
    annual summary table (shortcut helper)."""
    with _ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_pre_tax_loss FROM annual_catastrophe_summary WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No annual catastrophe summary for year {year}.")
        return float(row[0])

def compute_ratio(numerator: float, denominator: float, precision: int = 2) -> float:
    """Return *(numerator / denominator)* rounded to *precision* decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator provided to compute_ratio is zero.")
    return round(numerator / denominator, precision)

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not required to solve the target task)
# ---------------------------------------------------------------------------

def list_event_names(year: int, db_path: Optional[str] = None) -> List[str]:
    """Return the names of all catastrophe events that occurred in *year*."""
    with _ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT event_name FROM catastrophe_events WHERE year = ? ORDER BY event_id;",
            (year,),
        )
        return [row[0] for row in cur.fetchall()]

def get_financial_metric(year: int, metric: str, db_path: Optional[str] = None) -> float:
    """Fetch an arbitrary financial *metric* (e.g., 'net_income') for *year*."""
    with _ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM financial_metrics
            WHERE year = ? AND metric = ?;
            """,
            (year, metric),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric}' not found for year {year}.")
        return float(row[0])

__all__ = [
    # Core tools for the main reasoning path
    "get_event_losses",
    "sum_values",
    "get_annual_pre_tax_loss",
    "compute_ratio",
    # Supplementary / distractor tools
    "list_event_names",
    "get_financial_metric",
]
