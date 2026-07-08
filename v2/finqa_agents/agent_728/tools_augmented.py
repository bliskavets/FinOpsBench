"""tools_augmented.py
--------------------------------------------------
Higher-level helper functions ("tools") that wrap read-only queries against
``synthetic_finance.db`` produced by *synthetic_db_generator_augmented.py*.

The philosophy is the same as in the initial environment but with a richer
schema and therefore a richer – and partially distracting – toolset.  Each
public function below is intended to be callable by an LLM agent.

Important implementation notes
==============================
1. The underlying SQLite file is opened in **read-only** mode so that an
   agent cannot mutate the data and thereby break deterministic evaluation.
2. Only abstractions are exposed – raw SQL access is *not* provided.
3. Some tools are strictly necessary to answer the target question while
   others return plausible yet irrelevant information to raise the reasoning
   difficulty.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple

###############################################################################
# Path to the SQLite database (must exist before these tools are invoked)
###############################################################################
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed to the agent)
###############################################################################

def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* connection to the finance database."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple = ()):
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("Query returned no rows: " + query)
    return rows[0][0]

###############################################################################
#                           PUBLIC TOOLS (agent-visible)                      #
###############################################################################

# ---------------------------------------------------------------------------
# *Discovery* utilities – reveal what plans & categories exist
# ---------------------------------------------------------------------------

def list_all_plan_names() -> List[str]:
    """Return the *names* of every benefit plan recorded in the system.

    Output example::
        ["Supplemental Savings Plan", "Defined Contribution 401(k) Plan", ...]
    """
    rows = _fetchall("SELECT name FROM plans ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_plan_id_by_name(plan_name: str) -> int:
    """Given the exact *plan_name*, return its internal numeric identifier.

    Args:
        plan_name: The human-readable plan name as returned by
                    ``list_all_plan_names``.
    Returns:
        The integer ``plan_id`` (primary key in ``plans``).
    """
    return int(_fetchone("SELECT plan_id FROM plans WHERE name = ?;", (plan_name,)))


def list_plan_categories() -> List[str]:
    """Return every distinct *category* label used to classify benefit plans.

    This is largely a distractor for the target question, but mimics the sort
    of metadata one could explore.
    """
    rows = _fetchall("SELECT DISTINCT category FROM plans ORDER BY category ASC;")
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# *Expense* utilities – expose yearly figures per plan
# ---------------------------------------------------------------------------

def list_available_years_for_plan(plan_id: int) -> List[int]:
    """Return the set of calendar years for which *expense* data exists for
    the specified plan.

    Args:
        plan_id: The numeric identifier obtained via ``get_plan_id_by_name``.
    Returns:
        A list of integer years sorted in ascending order.
    """
    rows = _fetchall(
        "SELECT year FROM plan_expenses WHERE plan_id = ? ORDER BY year ASC;",
        (plan_id,),
    )
    return [r[0] for r in rows]


def get_expense_for_plan_year(plan_id: int, year: int) -> float:
    """Return the expense amount *in millions* of USD for the given plan/year.

    Args:
        plan_id: Numeric identifier of the plan.
        year:    Calendar year of interest.

    Output:
        Floating-point number – e.g. ``0.9`` stands for 0.9 million USD.
    """
    return float(
        _fetchone(
            "SELECT amount_million FROM plan_expenses WHERE plan_id = ? AND year = ?;",
            (plan_id, year),
        )
    )

# ---------------------------------------------------------------------------
# *Convenience* aggregation utilities – not strictly necessary but useful
# ---------------------------------------------------------------------------

def sum_expenses_for_plan_between_years(plan_id: int, start_year: int, end_year: int) -> float:
    """Compute the *sum* of expenses for ``plan_id`` inclusive of the year-range
    ``start_year`` … ``end_year``.  Provided mostly for convenience; an agent
    may still choose to call the lower-level functions and implement the
    aggregation itself.
    """
    total = _fetchone(
        """
        SELECT SUM(amount_million)
        FROM plan_expenses
        WHERE plan_id = ? AND year BETWEEN ? AND ?;
        """,
        (plan_id, start_year, end_year),
    )
    # SQLite returns None when SUM over zero rows – guard against that.
    return float(total or 0.0)

# ---------------------------------------------------------------------------
# *Distractor* utilities – information not required for the present task
# ---------------------------------------------------------------------------

def list_years_and_amounts_by_category(category: str) -> List[Tuple[int, float]]:
    """Return (year, amount) pairs for **all** plans under the supplied *category*.

    Potentially helpful for broader analytics but irrelevant to the current
    question.  Included to increase the branching factor for an exploring
    agent.
    """
    rows = _fetchall(
        """
        SELECT e.year, e.amount_million
        FROM plans p
        JOIN plan_expenses e ON p.plan_id = e.plan_id
        WHERE p.category = ?
        ORDER BY e.year ASC;
        """,
        (category,),
    )
    return [(r[0], r[1]) for r in rows]


def get_currency_for_plan(plan_id: int) -> str:
    """Return the ISO currency code used to record expenses for *plan_id*.

    All rows are actually "USD" but an agent has no way of knowing this a
    priori; the function exists as yet another possible distraction.
    """
    return str(_fetchone("SELECT currency FROM plans WHERE plan_id = ?;", (plan_id,)))
