"""tools_augmented.py

High-level helper functions ("tools") that an agent can invoke when working
with the *augmented* synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The functions are intentionally designed so that retrieving the pieces of
data required to answer the question (average interest-income for 2017 &
2018) takes more than one step.  At the same time, we expose extra tools that
return irrelevant but plausibly attractive information to increase the search
space for an automated agent.

NOTE:  All numbers are stored in millions of USD unless explicitly stated
otherwise.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – NOT exposed to the agent.
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:  # pragma: no cover – trivial
    """Return a read-only SQLite connection to the local synthetic DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tool functions (visible to the agent).
# ---------------------------------------------------------------------------

# 1) Schema-exploration helpers – encourage the agent to discover how data is
#    organised.


def list_available_metrics() -> List[str]:
    """Return the *names* of all metrics present in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_name FROM metrics ORDER BY metric_name ASC;")
        return [row[0] for row in cur.fetchall()]


def get_metric_id_by_name(metric_name: str) -> int:
    """Map a human-readable *metric_name* (e.g. "interest_income") to its ID."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT metric_id FROM metrics WHERE metric_name = ?;",
            (metric_name,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' does not exist in the DB.")
    return int(row[0])


# 2) Year discovery helpers – second hop on the route to the answer.


def list_years_for_metric(metric_id: int) -> List[int]:
    """Return all fiscal years for which *metric_id* has a stored value."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT fiscal_year FROM metric_values WHERE metric_id = ? ORDER BY fiscal_year ASC;",
            (metric_id,),
        )
        return [int(row[0]) for row in cur.fetchall()]


# 3) Actual value retrieval – final hop to the atomic numbers.


def get_metric_value(metric_id: int, year: int) -> float:
    """Return the amount (in millions) for *metric_id* during *year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM metric_values WHERE metric_id = ? AND fiscal_year = ?;",
            (metric_id, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No value stored for metric_id={metric_id} in fiscal year {year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Convenience aggregators (not strictly necessary, but useful).
# ---------------------------------------------------------------------------


def compute_average(values: List[float]) -> float:
    """Return the arithmetic mean of *values* (expects non-empty list)."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(values) / len(values)


# ---------------------------------------------------------------------------
# Distractor / non-essential tools – they look tempting but are useless for
# answering the specific question.  Their presence increases the branching
# factor of the search space.
# ---------------------------------------------------------------------------


def get_total_revenue_for_year(year: int) -> float:
    """Return *revenue* for the given year.  (Distractor metric.)"""
    revenue_metric_id = get_metric_id_by_name("revenue")
    return get_metric_value(revenue_metric_id, year)


def get_quarter_ids_for_year(year: int) -> List[int]:
    """List quarter_ids belonging to *year*.  Purely a distractor."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT quarter_id FROM quarters WHERE fiscal_year = ? ORDER BY quarter ASC;",
            (year,),
        )
        return [int(row[0]) for row in cur.fetchall()]


def get_quarterly_metric_value(metric_id: int, quarter_id: int) -> float:
    """Retrieve a quarterly value (distractor)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM quarterly_metric_values WHERE metric_id = ? AND quarter_id = ?;",
            (metric_id, quarter_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("No quarterly data for the given pair of metric & quarter.")
    return float(row[0])


def get_interest_income_breakdown(year: int) -> Dict[str, float]:
    """Return a mapping {source -> amount} breaking down interest income.
    Distractor – totals roughly sum to annual figure but are not required.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT source, amount FROM interest_income_breakdown WHERE fiscal_year = ?;",
            (year,),
        )
        return {src: float(amt) for src, amt in cur.fetchall()}
