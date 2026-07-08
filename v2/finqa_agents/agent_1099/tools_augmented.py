"""tools_augmented.py
-------------------------------------------------
High-level, task-oriented tool suite for the *augmented* synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

The agent does **not** have direct SQL access – it must interact exclusively
through the functions exposed here.  The API surface is deliberately richer
than required so that solving the task involves identifying the correct
sequence of calls while ignoring potential distractors.
"""

import os
import sqlite3
from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Low-level internal helper
# ---------------------------------------------------------------------------


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the augmented finance DB."""
    db_path = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Core retrieval tools (expected to be used in the optimal plan)
# ---------------------------------------------------------------------------


def fetch_segment_id(segment_name: str) -> int:
    """Return the internal numeric id for the given segment (case-insensitive)."""
    query = "SELECT id FROM segments WHERE LOWER(name)=LOWER(?)"
    with _get_connection() as conn:
        cur = conn.execute(query, (segment_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Segment '{segment_name}' not found")
    return row[0]



def fetch_metric_id(metric_name: str) -> int:
    """Return the internal id for a metric such as ``net_sales`` or ``segment_income``."""
    query = "SELECT id FROM metrics WHERE LOWER(name)=LOWER(?)"
    with _get_connection() as conn:
        cur = conn.execute(query, (metric_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found")
    return row[0]



def get_metric_value(segment_id: int, metric_id: int, year: int) -> float:
    """Retrieve the numeric *value_millions* for ``segment_id``/``metric_id`` in ``year``."""
    query = (
        "SELECT value_millions FROM financial_values "
        "WHERE segment_id=? AND metric_id=? AND year=?"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (segment_id, metric_id, year))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No value for segment_id={segment_id}, metric_id={metric_id}, year={year}"
        )
    return float(row[0])



def get_metric_value_by_name(segment_name: str, metric_name: str, year: int) -> float:
    """Convenience wrapper around *two hops* (segment→id, metric→id→value)."""
    sid = fetch_segment_id(segment_name)
    mid = fetch_metric_id(metric_name)
    return get_metric_value(sid, mid, year)


# ---------------------------------------------------------------------------
# Calculation helpers (pure python logic – no DB access)
# ---------------------------------------------------------------------------


def compute_operating_income_return(net_sales_millions: float, segment_income_millions: float) -> float:
    """Compute income return (margin) in percent given sales & income numbers."""
    if net_sales_millions == 0:
        raise ZeroDivisionError("Net sales cannot be zero.")
    return (segment_income_millions / net_sales_millions) * 100.0



def calculate_ratio(numerator: float, denominator: float) -> float:
    """Generic percentage helper (numerator / denominator * 100)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    return (numerator / denominator) * 100.0


# ---------------------------------------------------------------------------
# Supplemental / potentially misleading tools
# ---------------------------------------------------------------------------


def list_available_metrics(segment_name: str, year: int) -> List[str]:
    """Return all metric names present for *segment* in *year* (could be large)."""
    sid = fetch_segment_id(segment_name)
    query = (
        "SELECT m.name FROM financial_values f "
        "JOIN metrics m ON f.metric_id = m.id "
        "WHERE f.segment_id=? AND f.year=?"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (sid, year))
        rows = cur.fetchall()
    return [r[0] for r in rows]



def get_operating_margin_direct(segment_name: str, year: int) -> float:
    """Return the pre-computed *operating_margin* metric (if stored)."""
    try:
        return get_metric_value_by_name(segment_name, "operating_margin", year)
    except Exception as e:
        raise RuntimeError(
            "Operating margin not directly stored for the specified key – must be computed"
        ) from e


# ---------------------------------------------------------------------------
# Utility – debugging aid (not intended for agent usage)
# ---------------------------------------------------------------------------


def _demo():
    """Quick manual run for library validation."""
    seg = "performance and applied coatings"
    year = 2005
    net = get_metric_value_by_name(seg, "net_sales", year)
    inc = get_metric_value_by_name(seg, "segment_income", year)
    print("Net sales:", net)
    print("Income    :", inc)
    print("Margin %  :", compute_operating_income_return(net, inc))


if __name__ == "__main__":
    _demo()
