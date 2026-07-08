import sqlite3
from typing import List, Union, Tuple

"""tools_augmented.py

A richer toolset that works with the *augmented* synthetic database created by
`synthetic_db_generator_augmented.py`.  The tools are purposely split so that
an agent must chain several calls (≥2 hops) to arrive at the correct result.
Only abstract, human-friendly functions are exposed – no raw SQL access.
"""

# ---------------------------------------------------------------------------
# Configuration – the DB path is fixed by the harness but kept configurable
# for completeness.
# ---------------------------------------------------------------------------
DB_PATH: str = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Union[Tuple, None]:
    """Run a parameterised query expected to return at most one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a parameterised query that may return many rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools – available to the agent
# ---------------------------------------------------------------------------

def resolve_plan_identifier(identifier: str) -> int:
    """Return the *internal* numerical plan-ID corresponding to a given plan
    name *or* alias.

    This abstracts away the join between `plans` and `plan_aliases`.

    Parameters
    ----------
    identifier : str
        The human-readable plan name or any known alias (case-insensitive).

    Returns
    -------
    int
        Internal primary-key ID for the plan.
    """
    # Try direct name match first
    row = _fetch_one(
        "SELECT plan_id FROM plans WHERE LOWER(plan_name) = LOWER(?)", (identifier,)
    )
    if row:
        return int(row[0])

    # Fall back to alias lookup
    row = _fetch_one(
        """
        SELECT plan_id FROM plan_aliases
        WHERE LOWER(alias) = LOWER(?)
        """,
        (identifier,),
    )
    if row:
        return int(row[0])

    raise ValueError("Unknown plan identifier provided.")


def fetch_plan_assets(plan_id: int, fiscal_year: int) -> float:
    """Retrieve **net assets (in millions)** for a particular plan & year.

    Parameters
    ----------
    plan_id : int
        Internal plan identifier obtained from `resolve_plan_identifier`.
    fiscal_year : int
        Four-digit fiscal year, e.g. 2008.
    """
    row = _fetch_one(
        """
        SELECT net_assets_million
        FROM plan_yearly_assets
        WHERE plan_id = ? AND fiscal_year = ?
        """,
        (plan_id, fiscal_year),
    )
    if row is None:
        raise ValueError("No asset data for the specified plan/year.")
    return float(row[0])


def calculate_difference(later_period_value: float, earlier_period_value: float) -> float:
    """Return `later_period_value − earlier_period_value`, rounded to one decimal.

    Useful for computing period-over-period changes once the raw figures have
    been obtained via other tools.
    """
    return round(later_period_value - earlier_period_value, 1)


def list_plans_by_category(category: str) -> List[str]:
    """Return *names* of all plans in a given category (e.g., "Defined Contribution").
    Primarily a distractor / exploration aid – **not** essential for the
    target question but may entice the agent down false leads.
    """
    rows = _fetch_all(
        "SELECT plan_name FROM plans WHERE LOWER(category) = LOWER(?)", (category,)
    )
    return [r[0] for r in rows]


def fetch_annual_contribution(plan_id: int, fiscal_year: int) -> float:
    """Return total *contributions* (in millions) made to a plan in a given year.
    This data is *irrelevant* to computing the net-asset change but could serve
    as a decoy tool.
    """
    row = _fetch_one(
        """
        SELECT contribution_million
        FROM plan_yearly_contributions
        WHERE plan_id = ? AND fiscal_year = ?
        """,
        (plan_id, fiscal_year),
    )
    if row is None:
        raise ValueError("No contribution data for that plan/year.")
    return float(row[0])
