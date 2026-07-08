import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

"""
A richer tools module that exposes a *layer of business-oriented helper
functions* on top of the augmented synthetic_finance.db produced in step-5.

The DB schema (see generator for details) is intentionally more complex and is
NOT meant to be accessed directly by an agent.  Instead, the functions below
encapsulate common queries that an analyst would reasonably perform:

1. Discover what plans / aliases / fiscal years exist.
2. Resolve a user-facing alias to a canonical plan name.
3. Retrieve the number of shares (in thousands) reserved for a plan in a given
   fiscal year.
4. Compute aggregate totals across *all* plans for a year.

Alongside the core utilities, a handful of "nice-to-have" helper functions are
provided.  These expose information that is *not* necessary for the target
question and may therefore serve as mild distractions for an LLM agent.
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers
###############################################################################

def _get_ro_connection():
    """Return a *read-only* SQLite connection."""
    # immutable=1   -> open DB read-only (prevents accidental writes)
    # mode=ro       -> explicit read-only mode (older SQLite versions)
    return sqlite3.connect(f"file:{DB_PATH.as_posix()}?immutable=1&mode=ro", uri=True)


###############################################################################
# Domain-oriented public tool functions
###############################################################################

@lru_cache(maxsize=None)
def list_all_plan_names() -> List[str]:
    """Return a list of every canonical plan name (alphabetically sorted)."""
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute("SELECT plan_name FROM plans ORDER BY plan_name;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


@lru_cache(maxsize=None)
def list_all_aliases() -> List[str]:
    """Return every textual alias that maps to a plan (may include canonical names)."""
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute("SELECT alias_name FROM plan_aliases ORDER BY alias_name;")
    aliases = [r[0] for r in cur.fetchall()]
    conn.close()
    return aliases


@lru_cache(maxsize=None)
def resolve_alias(alias_or_name: str) -> Optional[str]:
    """Convert *alias_or_name* to a canonical plan name.

    If *alias_or_name* is already the canonical name, it is returned unchanged.
    If it is found in *plan_aliases*, the corresponding canonical name is
    returned.  When the input cannot be resolved, *None* is returned.
    """
    conn = _get_ro_connection()
    cur = conn.cursor()

    # 1) Check if provided string matches a canonical name exactly --------------
    cur.execute("SELECT plan_name FROM plans WHERE plan_name = ?;", (alias_or_name,))
    row = cur.fetchone()
    if row:
        conn.close()
        return row[0]

    # 2) Otherwise try alias resolution ----------------------------------------
    cur.execute(
        """
        SELECT p.plan_name
        FROM plan_aliases a
        JOIN plans p ON p.plan_id = a.plan_id
        WHERE a.alias_name = ?;
        """,
        (alias_or_name,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def list_available_fiscal_years() -> List[int]:
    """Return all fiscal years for which *any* share data exist (ascending order)."""
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT fiscal_year FROM yearly_plan_shares ORDER BY fiscal_year;")
    years = [r[0] for r in cur.fetchall()]
    conn.close()
    return years


def get_yearly_shares_kt(plan_name: str, fiscal_year: int) -> int:
    """Return shares (in thousands) reserved for *plan_name* in *fiscal_year*.

    If there is no entry for the given (plan, year) a ValueError is raised.
    """
    canonical = resolve_alias(plan_name)
    if canonical is None:
        raise ValueError(f"Unknown plan or alias: {plan_name}")

    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT y.shares_kt
        FROM yearly_plan_shares y
        JOIN plans p USING (plan_id)
        WHERE p.plan_name = ? AND y.fiscal_year = ?;
        """,
        (canonical, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No share information for plan '{canonical}' in fiscal year {fiscal_year}.")
    return row[0]


def sum_total_yearly_shares_kt(fiscal_year: int) -> int:
    """Return the aggregate shares (in thousands) across *all* plans for *fiscal_year*."""
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute("SELECT SUM(shares_kt) FROM yearly_plan_shares WHERE fiscal_year = ?;", (fiscal_year,))
    total, = cur.fetchone()
    conn.close()
    # SQLite SUM over no rows returns None → treat as 0
    return total or 0


###############################################################################
# Convenience / distractor helpers (not strictly required for the main task)
###############################################################################

def list_plans_by_category(category_name: str) -> List[str]:
    """Return canonical plan names that belong to *category_name*.

    Useful to obtain thematic groupings, yet _not_ necessary for answering the
    target percentage question – could therefore distract a naive agent.
    """
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT p.plan_name
        FROM plans p
        JOIN plan_categories c ON c.category_id = p.category_id
        WHERE c.category_name = ?
        ORDER BY p.plan_name;
        """,
        (category_name,),
    )
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def get_cumulative_shares_kt(plan_name: str) -> int:
    """Return the *cumulative* shares across all years for *plan_name* (distractor)."""
    canonical = resolve_alias(plan_name)
    if canonical is None:
        raise ValueError(f"Unknown plan or alias: {plan_name}")

    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(y.shares_kt)
        FROM yearly_plan_shares y
        JOIN plans p USING (plan_id)
        WHERE p.plan_name = ?;
        """,
        (canonical,),
    )
    total, = cur.fetchone()
    conn.close()
    return total or 0
