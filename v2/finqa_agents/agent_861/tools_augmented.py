import os
import sqlite3
from typing import List, Optional, Tuple

"""
Toolbox (augmented version)
--------------------------
A richer collection of helper functions designed for an agent to interact with the
augmented synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.

The database is intentionally normalised and noisy.  The tools below provide various
levels of abstraction – from generic helpers such as `get_share_metric_amount` to
very specific wrappers like `get_basic_average_shares`.  Several utilities expose
information that is completely irrelevant to the target question, and therefore
can mis-lead an incautious reasoning chain.

All queries are executed through a read-only SQLite connection.
"""

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_ro_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection (URI mode)."""
    path = db_path or DB_PATH
    uri = f"file:{path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Core share-related tools (actually useful for the target question)
# ---------------------------------------------------------------------------

def list_metrics_for_year(year: int) -> List[str]:
    """Return a list of all share metric names available for the given year."""
    query = "SELECT DISTINCT metric FROM share_metrics WHERE year = ? ORDER BY metric"
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        return [row[0] for row in cur.fetchall()]


def get_share_metric_amount(year: int, metric: str) -> float:
    """Generic accessor: fetch the numeric value of a share metric in a given year."""
    query = "SELECT amount FROM share_metrics WHERE year = ? AND metric = ?"
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year, metric))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric}' for year {year} not found")
        return row[0]


# Thin convenience wrappers around the generic accessor

def get_basic_average_shares(year: int) -> float:
    """Weighted-average shares outstanding for basic EPS (millions)."""
    return get_share_metric_amount(year, "basic")


def get_diluted_average_shares(year: int) -> float:
    """Weighted-average shares outstanding for diluted EPS (millions)."""
    return get_share_metric_amount(year, "diluted")


def get_effect_of_dilutive_awards(year: int) -> float:
    """Incremental effect of dilutive stock options and other equity awards (millions)."""
    return get_share_metric_amount(year, "dilutive_effect")


# ---------------------------------------------------------------------------
# Distraction / supplementary tools – not required for the answer
# ---------------------------------------------------------------------------

def list_fiscal_years() -> List[int]:
    """Return all fiscal years present in the warehouse (ascending order)."""
    query = "SELECT year FROM fiscal_years ORDER BY year"
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(query)
        return [row[0] for row in cur.fetchall()]


def get_share_repurchases(year: int) -> Tuple[float, float]:
    """Return a tuple (shares_repurchased_millions, cost_million_usd) for the year."""
    query = "SELECT shares, cost_million_usd FROM share_repurchases WHERE year = ?"
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Repurchase data for {year} not available")
        return row[0], row[1]


def list_available_kpis(year: int) -> List[str]:
    """Return names of the miscellaneous KPIs stored for a given year."""
    query = "SELECT DISTINCT kpi_name FROM other_kpis WHERE year = ? ORDER BY kpi_name"
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        return [row[0] for row in cur.fetchall()]


def get_other_kpi_value(year: int, kpi_name: str) -> float:
    """Fetch an arbitrary financial KPI value that is unrelated to the target question."""
    query = "SELECT kpi_value FROM other_kpis WHERE year = ? AND kpi_name = ?"
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year, kpi_name))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"KPI '{kpi_name}' for {year} not found")
        return row[0]


__all__ = [
    # Core utilities
    "list_metrics_for_year",
    "get_share_metric_amount",
    "get_basic_average_shares",
    "get_diluted_average_shares",
    "get_effect_of_dilutive_awards",
    # Distractions
    "list_fiscal_years",
    "get_share_repurchases",
    "list_available_kpis",
    "get_other_kpi_value",
]