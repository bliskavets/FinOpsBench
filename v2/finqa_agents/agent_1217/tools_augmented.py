"""tools_augmented.py
-------------------------------------------------
Toolset for interacting with the *augmented* synthetic_finance.db database that
was produced by synthetic_db_generator_augmented.py (step-5).

Each tool is a narrowly-scoped helper that can be invoked by a language-model
agent through the smol-agents Tool abstraction.  No direct SQL access is
exposed to the agent; instead, these wrappers provide semantically meaningful
operations ("get the segment id for a given company", "fetch a metric value",
etc.).  Multiple tools must typically be chained together to retrieve any
non-trivial piece of information, thereby creating a multi-hop reasoning task.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple

# Default location where the DB generator stores the database.  The harness can
# monkey-patch this at runtime if it puts the DB elsewhere.
DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helper — NOT exposed as a tool
###############################################################################

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SQL query against the synthetic database and return rows."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    con.close()
    return rows

###############################################################################
# Tools – the functions below are intended to be exposed to an agent
###############################################################################

def list_companies() -> List[str]:
    """Return the names of all companies available in the synthetic database."""
    rows = _query_db("SELECT name FROM companies ORDER BY name;")
    return [r[0] for r in rows]


def get_company_id_by_name(company_name: str) -> int:
    """Return the company_id corresponding to *company_name* (exact match)."""
    rows = _query_db(
        "SELECT company_id FROM companies WHERE name = ?;", (company_name,)
    )
    if not rows:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return rows[0][0]


def list_segments_for_company(company_id: int) -> List[str]:
    """List segment names that belong to *company_id*."""
    rows = _query_db(
        "SELECT segment_name FROM segments WHERE company_id = ? ORDER BY segment_name;",
        (company_id,),
    )
    return [r[0] for r in rows]


def get_segment_id_by_name(company_id: int, segment_name: str) -> int:
    """Return segment_id for a given *segment_name* under *company_id*."""
    rows = _query_db(
        """
        SELECT segment_id FROM segments
        WHERE company_id = ? AND segment_name = ?;
        """,
        (company_id, segment_name),
    )
    if not rows:
        raise ValueError(
            f"Segment '{segment_name}' not found for company id {company_id}."
        )
    return rows[0][0]


def list_available_metrics() -> List[str]:
    """Return the list of all metric names (e.g., 'net_revenue')."""
    rows = _query_db("SELECT metric_name FROM financial_metrics ORDER BY metric_name;")
    return [r[0] for r in rows]


def get_metric_id_by_name(metric_name: str) -> int:
    """Return metric_id for the supplied *metric_name* (exact match)."""
    rows = _query_db(
        "SELECT metric_id FROM financial_metrics WHERE metric_name = ?;",
        (metric_name,),
    )
    if not rows:
        raise ValueError(f"Metric '{metric_name}' not present in database.")
    return rows[0][0]


def get_financial_metric_value(
    segment_id: int, metric_id: int, fiscal_year: int
) -> float:
    """Retrieve the *amount_million* value for the given keys.

    Parameters
    ----------
    segment_id : int
        The numeric ID for the business segment.
    metric_id : int
        The numeric ID for the financial metric (e.g., net_revenue).
    fiscal_year : int
        Year for which to obtain the metric value.

    Returns
    -------
    float
        The amount expressed in USD millions.
    """

    rows = _query_db(
        """
        SELECT amount_million FROM financials
        WHERE segment_id = ? AND metric_id = ? AND fiscal_year = ?;
        """,
        (segment_id, metric_id, fiscal_year),
    )
    if not rows:
        raise ValueError(
            f"Financial metric not found for seg={segment_id}, metric={metric_id}, year={fiscal_year}."
        )
    return rows[0][0]


def calculate_percentage_change(previous: float, current: float) -> float:
    """Calculate percentage change from *previous* to *current* (1-decimal rounding)."""
    if previous == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero base value.")
    pct = (current - previous) / previous * 100.0
    return round(pct, 1)

###############################################################################
# Convenience / potential decoy tools (may distract an agent)
###############################################################################

def get_operating_income(segment_id: int, fiscal_year: int) -> float:
    """Return *operating_income* (metric) for a segment/year — likely irrelevant."""
    metric_id = get_metric_id_by_name("operating_income")
    return get_financial_metric_value(segment_id, metric_id, fiscal_year)


def get_gross_revenue(segment_id: int, fiscal_year: int) -> float:
    """Return *gross_revenue* for a segment/year — often larger than net revenue."""
    metric_id = get_metric_id_by_name("gross_revenue")
    return get_financial_metric_value(segment_id, metric_id, fiscal_year)
