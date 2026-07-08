import os
import sqlite3
from typing import Dict, List, Tuple, Optional

"""
Tools – Augmented Edition
=========================
These are the ONLY entry-points that an agent will be allowed to call when
interacting with the augmented synthetic environment.  The raw SQL layer is
hidden behind a very small set of narrowly-scoped helper functions so that the
agent must chain several tool invocations together (multi-hop reasoning) in
order to answer the question.

The key information an agent ultimately needs is hidden across two logical
areas of the database:
1. revenue_breakdown   – used to *derive* "Net Revenue" for a given year via
   the formula  product_revenue + service_revenue – discounts.
2. income_components   – contains many metrics, one of which is the required
   "net_income" value.

To increase the cognitive load, we purposely expose granular tools that each
return only a *single* primitive value.  The agent must therefore orchestrate
calls to multiple tools and perform arithmetic with the general-purpose math
helpers provided further below.
"""

# -----------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# -----------------------------------------------------------------------------
_DB_PATH: str = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_single(query: str, params: Tuple) -> float:
    """Low-level DB accessor that returns a single float cell or raises."""
    conn: Optional[sqlite3.Connection] = None
    try:
        conn = sqlite3.connect(_DB_PATH)
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in the database.")
        return float(row[0])
    finally:
        if conn is not None:
            conn.close()


# -----------------------------------------------------------------------------
# Public data-retrieval tools
# -----------------------------------------------------------------------------

def fetch_product_revenue(year: int) -> float:
    """Return *product* revenue for the specified fiscal year."""
    return _fetch_single(
        "SELECT value FROM revenue_breakdown WHERE year = ? AND category = 'product_revenue';",
        (year,),
    )


def fetch_service_revenue(year: int) -> float:
    """Return *service* revenue for the specified fiscal year."""
    return _fetch_single(
        "SELECT value FROM revenue_breakdown WHERE year = ? AND category = 'service_revenue';",
        (year,),
    )


def fetch_total_discounts(year: int) -> float:
    """Return total revenue *discounts* for the specified fiscal year (positive number)."""
    return _fetch_single(
        "SELECT value FROM revenue_breakdown WHERE year = ? AND category = 'discounts';",
        (year,),
    )


def fetch_income_statement_metric(year: int, metric_name: str) -> float:
    """Return a specific metric (e.g. 'net_income', 'gross_profit') for a year."""
    return _fetch_single(
        "SELECT value FROM income_components WHERE year = ? AND component = ?;",
        (year, metric_name),
    )


# -----------------------------------------------------------------------------
# Arithmetic & formatting helpers – also public to the agent
# -----------------------------------------------------------------------------

def compute_net_revenue(product_rev: float, service_rev: float, discounts: float) -> float:
    """Combine revenue components into a single Net Revenue figure."""
    return product_rev + service_rev - discounts


def subtract(a: float, b: float) -> float:
    """Return a – b (provided for convenience and chaining)."""
    return a - b


def add(a: float, b: float) -> float:
    """Return a + b (provided for convenience and chaining)."""
    return a + b


def calculate_ratio(numerator: float, denominator: float) -> float:
    """Return numerator / denominator.  Raises if denominator is zero."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when calculating a ratio.")
    return numerator / denominator


def to_percentage(value: float, decimals: int = 1) -> str:
    """Format a numeric value as a percentage string (e.g., 0.055 -> '5.5%')."""
    return f"{round(value * 100, decimals)}%"
