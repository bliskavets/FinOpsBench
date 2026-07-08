"""tools_augmented.py
A richer (and slightly more confusing) toolset that exposes *indirect* access to the
augmented synthetic finance database produced by `synthetic_db_generator_augmented.py`.
Each tool is a small, documented helper intended to be composed with the others in order
for an agent to compute higher-level answers (e.g. an average across years).

The DB schema (for reference) – **NOT** mentioned in the system prompt:
    quarterly_financials(year, quarter, metric, amount_million)
    metric_lookup(metric_code, friendly_name)

Important design considerations:
1.  No tool lets the agent run arbitrary SQL – only curated, high-level helpers.
2.  The information necessary for the target question (average CapEx 2011-2013) is
    deliberately split across multiple quarters, forcing at least two hops:
       • obtain the list of years that have CAPEX data
       • fetch the four quarterly CAPEX numbers for each such year
       • aggregate to annual totals and then to a multi-year average.
3.  A handful of distracting / non-essential tools are also provided to make the
    environment noisier.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Dict, Any

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper – never exposed as a tool
# ---------------------------------------------------------------------------

def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the finance DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Core tools – likely useful for solving the task
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return all metric **codes** that exist in the `quarterly_financials` table.

    Example:
        >>> list_available_metrics()
        ['CAPEX', 'OPEX']
    """
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT DISTINCT metric FROM quarterly_financials ORDER BY metric ASC;")
        return [row[0] for row in cur.fetchall()]


def list_years_for_metric(metric_code: str) -> List[int]:
    """List all fiscal years for which *any* quarterly data exists for the given metric code.

    Parameters
    ----------
    metric_code : str
        The canonical metric code such as 'CAPEX', 'OPEX', 'R&D', ...
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(
            "SELECT DISTINCT year FROM quarterly_financials WHERE metric = ? ORDER BY year ASC;",
            (metric_code.upper(),),
        )
        return [row[0] for row in cur.fetchall()]


def fetch_quarterly_metric(year: int, metric_code: str) -> List[float]:
    """Retrieve the *four* quarterly values (Q1–Q4) for the given metric & year.

    Returns
    -------
    list[float]
        A list ordered by quarter number. Raises ValueError if no data is found.
    """
    year = int(year)
    metric_code = metric_code.upper()
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT quarter, amount_million
            FROM quarterly_financials
            WHERE year = ? AND metric = ?
            ORDER BY quarter ASC;
            """,
            (year, metric_code),
        )
        rows = cur.fetchall()
        if len(rows) == 0:
            raise ValueError(f"No data for metric '{metric_code}' in year {year}.")

        # Ensure we have exactly four quarters; fill gaps with 0.0 (defensive)
        quarter_to_val: Dict[int, float] = {q: amt for q, amt in rows}
        return [quarter_to_val.get(q, 0.0) for q in range(1, 5)]


def sum_quarters(values: List[float]) -> float:
    """Utility helper that simply returns the sum of the provided numbers."""
    return float(sum(values))


# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def fetch_single_quarter_metric(year: int, quarter: int, metric_code: str) -> float:
    """Fetch an individual quarter value for a metric.

    Mainly exists as a *lower-level* alternative to `fetch_quarterly_metric` and
    could lure an agent into four separate calls instead of one.
    """
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("Quarter must be between 1 and 4.")
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount_million
            FROM quarterly_financials
            WHERE year = ? AND quarter = ? AND metric = ?;
            """,
            (int(year), int(quarter), metric_code.upper()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry for Q{quarter} {year} metric {metric_code}.")
        return float(row[0])


def get_metric_friendly_name(metric_code: str) -> str:
    """Return the human-friendly display name for a metric code.

    This is pure metadata; it is *not* required to solve the question but may
    be used by curious agents.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT friendly_name FROM metric_lookup WHERE metric_code = ?;", (metric_code.upper(),))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric code '{metric_code}' not recognised.")
        return row[0]


def list_metrics_with_friendly_names() -> List[Tuple[str, str]]:
    """Return all metrics along with their friendly display names."""
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT metric_code, friendly_name FROM metric_lookup ORDER BY metric_code ASC;")
        return [(row[0], row[1]) for row in cur.fetchall()]