import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Optional

"""
Augmented Tool Layer for the Synthetic Finance Environment
---------------------------------------------------------
These tools sit on top of the augmented SQLite database produced by
`synthetic_db_generator_augmented.py`.

Design goals for the augmented tool set:
1. Expose several granular helpers so that solving the task requires multiple
   tool invocations (multi-hop reasoning).
2. Add a few distraction helpers that are *not* relevant to the main question
   but look plausible to a finance-oriented agent.
3. Keep the API human-readable: function names and docstrings should clearly
   express each helper’s purpose.

NOTE:  All SQL access is done internally; callers do **not** manipulate SQL
statements directly.
"""

# ---------------------------------------------------------------------------
# Database location
# ---------------------------------------------------------------------------
DB_PATH: Path = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _open_ro_connection() -> sqlite3.Connection:
    """Open the SQLite database in *read-only* mode (safer for agents)."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Company-related helpers
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list with the *names* of all companies present in the DB."""
    query = "SELECT name FROM companies ORDER BY name"
    with _open_ro_connection() as conn:
        return [row[0] for row in conn.execute(query)]


def get_company_id(company_name: str) -> int:
    """Return the internal numeric identifier for `company_name`."""
    query = "SELECT id FROM companies WHERE name = ?"
    with _open_ro_connection() as conn:
        cur = conn.execute(query, (company_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown company: {company_name}")
        return int(row[0])


# ---------------------------------------------------------------------------
# Metric-related helpers
# ---------------------------------------------------------------------------

def list_metric_codes() -> List[str]:
    """Return *all* metric codes available in the DB (e.g. “DEBT_TO_CAPITAL”)."""
    query = "SELECT metric_code FROM metrics ORDER BY metric_code"
    with _open_ro_connection() as conn:
        return [row[0] for row in conn.execute(query)]


def get_metric_id(metric_code: str) -> int:
    """Return the numeric ID attached to `metric_code`.  Raises if not found."""
    query = "SELECT id FROM metrics WHERE metric_code = ?"
    with _open_ro_connection() as conn:
        cur = conn.execute(query, (metric_code,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown metric code: {metric_code}")
        return int(row[0])


def get_metric_description(metric_code: str) -> str:
    """Return the human-readable description for a metric code."""
    query = "SELECT description FROM metrics WHERE metric_code = ?"
    with _open_ro_connection() as conn:
        cur = conn.execute(query, (metric_code,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown metric code: {metric_code}")
        return str(row[0])


def search_metrics_by_keyword(keyword: str) -> List[str]:
    """Return metric codes whose *description* contains the keyword (case-insensitive)."""
    kw = f"%{keyword.lower()}%"
    query = "SELECT metric_code FROM metrics WHERE LOWER(description) LIKE ?"
    with _open_ro_connection() as conn:
        return [row[0] for row in conn.execute(query, (kw,))]


# ---------------------------------------------------------------------------
# Fact-table access
# ---------------------------------------------------------------------------

def get_metric_value_by_ids(company_id: int, metric_id: int, year: int) -> float:
    """Low-level accessor returning the raw numeric value for a (company, metric, year)."""
    query = """
        SELECT value
        FROM   metric_values
        WHERE  company_id = ? AND metric_id = ? AND year = ?
    """
    with _open_ro_connection() as conn:
        cur = conn.execute(query, (company_id, metric_id, year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value for company_id={company_id}, metric_id={metric_id}, year={year}"
            )
        return float(row[0])


def get_metric_value(company_name: str, metric_code: str, year: int) -> float:
    """User-friendly wrapper that combines ID resolution + value fetch."""
    cid = get_company_id(company_name)
    mid = get_metric_id(metric_code)
    return get_metric_value_by_ids(cid, mid, year)


def fetch_time_series(company_name: str, metric_code: str) -> Dict[int, float]:
    """Return a {year: value} mapping for the given company & metric."""
    cid = get_company_id(company_name)
    mid = get_metric_id(metric_code)
    query = "SELECT year, value FROM metric_values WHERE company_id = ? AND metric_id = ?"
    with _open_ro_connection() as conn:
        return {int(yr): float(val) for yr, val in conn.execute(query, (cid, mid))}


# ---------------------------------------------------------------------------
# Simple arithmetic helpers (kept identical to the minimal env.)
# ---------------------------------------------------------------------------

def calculate_difference(old_value: float, new_value: float) -> float:
    """Return Δ = new_value − old_value (percentage-points change)."""
    return new_value - old_value


def format_as_signed_one_decimal(value: float) -> str:
    """Format *value* with one decimal place, keeping the sign for negatives."""
    return f"{value:+.1f}" if value < 0 else f"{value:.1f}"


# ---------------------------------------------------------------------------
# Distraction helpers (not needed for the correct answer but plausible)
# ---------------------------------------------------------------------------

def get_economic_indicator(country: str, indicator: str, year: int) -> Optional[float]:
    """Return an economic indicator value if present, else None (irrelevant to task)."""
    query = """
        SELECT value FROM economic_indicators
        WHERE country = ? AND indicator = ? AND year = ?
    """
    with _open_ro_connection() as conn:
        cur = conn.execute(query, (country, indicator, year))
        row = cur.fetchone()
        return None if row is None else float(row[0])


__all__ = [
    # Company helpers
    "list_companies",
    "get_company_id",
    # Metric helpers
    "list_metric_codes",
    "get_metric_id",
    "get_metric_description",
    "search_metrics_by_keyword",
    # Fact access
    "get_metric_value_by_ids",
    "get_metric_value",
    "fetch_time_series",
    # Maths / formatting
    "calculate_difference",
    "format_as_signed_one_decimal",
    # Distractions
    "get_economic_indicator",
]