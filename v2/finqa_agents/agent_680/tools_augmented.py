import sqlite3
from typing import List, Optional

"""
Tools (augmented)
=================
A richer collection of helper functions that operate on the **augmented**
SQLite database produced by `synthetic_db_generator_augmented.py`.

The design goal is to expose only business-meaningful primitives – no raw SQL –
so that a language-model agent has to chain several calls to reach the final
answer.  Some tools are useful, others are red-herrings.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal low-level helper (NOT meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools – id oriented (low-ish level)
# ---------------------------------------------------------------------------

def get_segment_id(segment_name: str) -> int:
    """Return the *segment_id* corresponding to *segment_name* (case-insensitive).
    Raises ValueError if not found.
    """
    row = _fetch_one(
        "SELECT segment_id FROM segments WHERE lower(name) = lower(?)", (segment_name,)
    )
    if row is None:
        raise ValueError(f"Unknown segment: {segment_name}")
    return int(row[0])


def get_market_id(market_name: str) -> int:
    """Return the *market_id* for a given market name (case-insensitive)."""
    row = _fetch_one(
        "SELECT market_id FROM end_markets WHERE lower(name) = lower(?)", (market_name,)
    )
    if row is None:
        raise ValueError(f"Unknown market: {market_name}")
    return int(row[0])


def get_metric_id(metric_name: str) -> int:
    """Return the *metric_id* for a given metric (case-insensitive)."""
    row = _fetch_one(
        "SELECT metric_id FROM metrics WHERE lower(name) = lower(?)", (metric_name,)
    )
    if row is None:
        raise ValueError(f"Unknown metric: {metric_name}")
    return int(row[0])

# ---------------------------------------------------------------------------
# Public tools – business oriented (higher level)
# ---------------------------------------------------------------------------

def get_segment_sales(segment_name: str, year: int, metric_name: str = "third_party_sales") -> float:
    """Retrieve the *amount* (USD millions) of *metric_name* for *segment_name* in *year*.
    Example:
        >>> get_segment_sales("engineered products and solutions", 2015)
        5342.0
    """
    seg_id = get_segment_id(segment_name)
    met_id = get_metric_id(metric_name)

    row = _fetch_one(
        """
        SELECT amount FROM sales_facts
        WHERE segment_id = ? AND year = ? AND metric_id = ?
        """,
        (seg_id, year, met_id),
    )
    if row is None:
        raise ValueError("No matching sales record found")
    return float(row[0])


def get_market_share_percentage(segment_name: str, market_name: str, year: int) -> float:
    """Return the *share_percentage* of a *segment* that is attributable to a
    given *market* in a particular *year*.
    """
    seg_id = get_segment_id(segment_name)
    mkt_id = get_market_id(market_name)

    row = _fetch_one(
        """
        SELECT share_percentage FROM market_share_facts
        WHERE segment_id = ? AND market_id = ? AND year = ?
        """,
        (seg_id, mkt_id, year),
    )
    if row is None:
        raise ValueError("No market-share record found for the inputs provided")
    return float(row[0])

# ---------------------------------------------------------------------------
# Utility / arithmetic helpers
# ---------------------------------------------------------------------------

def calculate_fraction(amount: float, percentage: float) -> float:
    """Return *percentage* of *amount*.
    Provided as a separate tool so the agent needs to combine retrieval & math.
    """
    return amount * (percentage / 100.0)

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (not required for the correct answer)
# ---------------------------------------------------------------------------

def list_all_segments() -> List[str]:
    """Return the names of all business segments available in the database."""
    rows = _fetch_all("SELECT name FROM segments ORDER BY name")
    return [r[0] for r in rows]


def list_metrics_for_segment(segment_name: str) -> List[str]:
    """Return all metric names available for a given segment (aggregated).
    Mostly noise – not needed for our specific calculation.
    """
    seg_id = get_segment_id(segment_name)
    rows = _fetch_all(
        """
        SELECT DISTINCT metrics.name
        FROM metrics
        JOIN sales_facts USING (metric_id)
        WHERE sales_facts.segment_id = ?
        ORDER BY metrics.name
        """,
        (seg_id,),
    )
    return [r[0] for r in rows]


def get_acquisition_targets(segment_name: str) -> List[str]:
    """Return a list of companies acquired by *segment_name* (decorative info)."""
    seg_id = get_segment_id(segment_name)
    rows = _fetch_all(
        "SELECT target_company FROM acquisitions WHERE segment_id = ? ORDER BY announcement",
        (seg_id,),
    )
    return [r[0] for r in rows]