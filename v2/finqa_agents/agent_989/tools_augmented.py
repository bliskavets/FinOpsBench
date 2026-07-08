import sqlite3
from pathlib import Path
from typing import List, Dict

"""
A richer tool-set that sits on top of the augmented database produced by
`synthetic_db_generator_augmented.py`.

The schema (recap)
==================
years(id, year)
metric_categories(id, name)
annual_metrics(id, year_id, category_id, metric_name, value_mn)

The answer we ultimately need involves the AOCE (Accumulated Other Comprehensive
Earnings) metric, which lives in the «Equity» category.  However, the tools do
*not* expose raw SQL.  Instead, they provide higher-level abstractions that an
LLM agent can compose.  Several additional tools are included as potential
“red-herrings” so that reasoning about which tools to chain remains
non-trivial.
"""

DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found – did you run the DB generator?"
        )
    # Open in read-only mode to prevent accidental writes.
    return sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Discovery helpers (navigation tools)
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all calendar years for which *any* metric data exists, sorted ASC."""
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT year FROM years ORDER BY year ASC;")
        return [int(r[0]) for r in cur.fetchall()]


def list_metric_categories() -> List[str]:
    """Return the names of all metric categories (e.g. «Equity», «Income Statement»)."""
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT name FROM metric_categories ORDER BY name ASC;")
        return [str(r[0]) for r in cur.fetchall()]


def list_metrics_for_year(year: int) -> List[str]:
    """List all metric names recorded for *year* across *all* categories."""
    query = (
        "SELECT metric_name "
        "FROM annual_metrics am JOIN years y ON am.year_id = y.id "
        "WHERE y.year = ? ORDER BY metric_name ASC;"
    )
    with _get_ro_connection() as conn:
        cur = conn.execute(query, (year,))
        return [str(r[0]) for r in cur.fetchall()]


# ---------------------------------------------------------------------------
# Metric-access tools
# ---------------------------------------------------------------------------

def fetch_metric_value(year: int, category: str, metric_name: str) -> float:
    """Return the *value_mn* for the specified (year, category, metric) triple.

    Parameters
    ----------
    year        : calendar year (e.g. 2007)
    category    : exact category name (case-insensitive lookup)
    metric_name : metric label (case-insensitive lookup)
    """
    sql = (
        "SELECT am.value_mn "
        "FROM annual_metrics am "
        "JOIN years y ON am.year_id = y.id "
        "JOIN metric_categories mc ON am.category_id = mc.id "
        "WHERE lower(mc.name) = lower(?) AND lower(am.metric_name) = lower(?) AND y.year = ?;"
    )
    with _get_ro_connection() as conn:
        cur = conn.execute(sql, (category, metric_name, year))
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"Metric '{metric_name}' under category '{category}' not found for year {year}."
        )
    return float(row[0])


def fetch_equity_metrics(year: int) -> Dict[str, float]:
    """Return *all* Equity category metrics for *year* as {metric_name: value}."""
    sql = (
        "SELECT am.metric_name, am.value_mn "
        "FROM annual_metrics am "
        "JOIN years y  ON am.year_id = y.id "
        "JOIN metric_categories mc ON am.category_id = mc.id "
        "WHERE lower(mc.name) = 'equity' AND y.year = ?;"
    )
    with _get_ro_connection() as conn:
        cur = conn.execute(sql, (year,))
        return {str(name): float(val) for name, val in cur.fetchall()}


# ---------------------------------------------------------------------------
# Numeric helpers
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> int:
    """Same helper as in the basic tool-set but reproduced here for convenience."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change when old value is 0.")
    pct = (new_value - old_value) / abs(old_value) * 100.0
    return round(pct)


# ---------------------------------------------------------------------------
# Distractor convenience wrappers (not needed for the correct solution)
# ---------------------------------------------------------------------------

def fetch_revenue(year: int) -> float:
    """Return the reported *Revenue* figure for *year* (millions USD)."""
    return fetch_metric_value(year, "Income Statement", "Revenue")


def fetch_net_income(year: int) -> float:
    """Return the reported *Net Income* figure for *year* (millions USD)."""
    return fetch_metric_value(year, "Income Statement", "Net Income")
