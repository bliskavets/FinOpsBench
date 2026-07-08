"""
Augmented Tools for the Synthetic Finance Environment
====================================================
These helpers sit **on top** of the richer database created by
`synthetic_db_generator_augmented.py`.  They intentionally expose a few generic
capabilities (searching for a metric, fetching values, listing years) together
with some *distractor* helpers that look useful but are not required to solve
our target question.

All helpers hide SQL details from the agent and therefore are the only approved
way to access the data.
"""

import os
import sqlite3
from typing import List, Dict, Tuple

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query and return all rows (internal helper)."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Core generic tools (needed for the *correct* multi-hop plan)
# ---------------------------------------------------------------------------

def list_metrics() -> List[str]:
    """Return a list of all metric names available in the database."""
    rows = _query_db("SELECT metric_name FROM metric_definitions ORDER BY metric_name;")
    return [r[0] for r in rows]


def search_metric(keyword: str) -> List[str]:
    """Search metric names that contain the given keyword (case-insensitive).

    Example
    -------
    >>> search_metric("tax rate")
    ['Adjusted Effective Tax Rate', 'Effective Tax Rate']
    """
    like_pattern = f"%{keyword.lower()}%"
    rows = _query_db(
        """
        SELECT metric_name
        FROM metric_definitions
        WHERE lower(metric_name) LIKE ?
        ORDER BY metric_name;
        """,
        (like_pattern,),
    )
    return [r[0] for r in rows]


def list_available_years(metric_name: str) -> List[int]:
    """Return the years for which a value exists for the given metric."""
    rows = _query_db(
        """
        SELECT year
        FROM yearly_metric_values AS y
        JOIN metric_definitions AS m ON m.metric_id = y.metric_id
        WHERE m.metric_name = ?
        ORDER BY year;
        """,
        (metric_name,),
    )
    return [r[0] for r in rows]


def retrieve_metric_value(metric_name: str, year: int) -> float:
    """Retrieve the numeric value for `metric_name` in `year`.

    Raises
    ------
    ValueError if the combination does not exist.
    """
    rows = _query_db(
        """
        SELECT value
        FROM yearly_metric_values AS y
        JOIN metric_definitions AS m ON m.metric_id = y.metric_id
        WHERE m.metric_name = ? AND y.year = ?;
        """,
        (metric_name, year),
    )
    if not rows:
        raise ValueError(f"Metric '{metric_name}' for year {year} not found.")
    return rows[0][0]


# ---------------------------------------------------------------------------
# Convenience wrappers & distractor helpers
# ---------------------------------------------------------------------------

def get_effective_tax_rate(year: int) -> float:
    """Return the *Effective* (NOT adjusted) tax rate for a given year.

    This is a *distractor* helper with a name similar to the true target.
    """
    return retrieve_metric_value("Effective Tax Rate", year)


def get_operating_cash_flow(year: int) -> float:
    """Return Operating Cash Flow (USD-millions) – totally irrelevant here."""
    return retrieve_metric_value("Operating Cash Flow", year)


# ---------------------------------------------------------------------------
# Public export list & mapping
# ---------------------------------------------------------------------------

TOOLS: Dict[str, object] = {
    # Core generic tools
    "list_metrics": list_metrics,
    "search_metric": search_metric,
    "list_available_years": list_available_years,
    "retrieve_metric_value": retrieve_metric_value,
    # Distractors / convenience wrappers
    "get_effective_tax_rate": get_effective_tax_rate,
    "get_operating_cash_flow": get_operating_cash_flow,
}

__all__ = list(TOOLS.keys())