import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Union

"""
Augmented tool-layer built on top of the more complex synthetic_finance.db
created in *synthetic_db_generator_augmented.py*.

Design principles
-----------------
1.  Keep every tool *narrow in scope* so that answering a question typically
    requires the agent to chain several calls together (multi-hop reasoning).
2.  Supply a mix of genuinely useful tools and "easy but WRONG" shortcuts to
    make the environment non-trivial for an LLM agent.
3.  All numbers are stored *in millions of U.S. dollars* (float).
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper (NOT exposed to agents directly)
# ---------------------------------------------------------------------------

def _fetchall(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SQL query and return *all* rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools – any function placed in the TOOLS registry is callable by agents
# ---------------------------------------------------------------------------

def search_plan_names(keyword: str) -> List[Tuple[int, str]]:
    """Return (plan_id, plan_name) tuples whose *official* plan name contains
    the given *keyword* (case-insensitive).
    """
    pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        """
        SELECT plan_id, plan_name
        FROM plans
        WHERE lower(plan_name) LIKE ?
        ORDER BY plan_id;
        """,
        (pattern,),
    )
    return rows


def search_plan_aliases(keyword: str) -> List[Tuple[int, str]]:
    """Return (plan_id, alias) tuples whose *alias* contains *keyword*.

    Many plans have informal names; this tool is helpful when the user only
    remembers a colloquial phrase (e.g. "bfi healthcare").
    """
    pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        """
        SELECT plan_id, alias
        FROM plan_aliases
        WHERE lower(alias) LIKE ?
        ORDER BY plan_id;
        """,
        (pattern,),
    )
    return rows


def list_liability_groups(plan_id: int) -> List[Tuple[int, str]]:
    """Given a *plan_id*, list all (group_id, group_desc) pairs registered
    for that plan.  Each group is a logical bucket of individual entries.
    """
    rows = _fetchall(
        """
        SELECT group_id, group_desc
        FROM liability_groups
        WHERE plan_id = ?
        ORDER BY group_id;
        """,
        (plan_id,),
    )
    return rows


def get_liability_entries_in_group(group_id: int) -> List[Dict[str, Union[str, float]]]:
    """Return every liability entry belonging to *group_id*.

    Each dictionary has keys:
        - reference_tag (str)
        - amount_mil     (float)
    """
    rows = _fetchall(
        """
        SELECT reference_tag, amount_mil
        FROM liability_entries
        WHERE group_id = ?
        ORDER BY reference_tag;
        """,
        (group_id,),
    )
    return [
        {"reference_tag": tag, "amount_mil": amt} for tag, amt in rows
    ]


def get_liability_amount(plan_id: int, reference_tag: str) -> float:
    """Return a *single* liability amount for (plan_id, reference_tag).

    If multiple groups hold the same tag for the same plan, the amounts are
    summed to make the behaviour deterministic.
    """
    rows = _fetchall(
        """
        SELECT amount_mil
        FROM liability_entries AS e
        JOIN liability_groups  AS g ON e.group_id = g.group_id
        WHERE g.plan_id = ? AND e.reference_tag = ?;
        """,
        (plan_id, reference_tag),
    )
    return sum(r[0] for r in rows)

# ---------------------------------------------------------------------------
# *Dangerous* helper – easy but often WRONG (acts as a red herring)
# ---------------------------------------------------------------------------

def sum_all_liabilities_for_plan(plan_id: int) -> float:
    """Return the grand total across *all* liability entries for a plan.

    WARNING: For questions that care only about a subset of reference tags,
    this number will be incorrect.  It is exposed intentionally to test an
    agent's ability to pick the right tool.
    """
    rows = _fetchall(
        """
        SELECT amount_mil FROM liability_entries
        JOIN liability_groups USING(group_id)
        WHERE plan_id = ?;
        """,
        (plan_id,),
    )
    return sum(r[0] for r in rows)

# ---------------------------------------------------------------------------
# Registry expected by smol-agents
# ---------------------------------------------------------------------------
TOOLS = {
    "search_plan_names": search_plan_names,
    "search_plan_aliases": search_plan_aliases,
    "list_liability_groups": list_liability_groups,
    "get_liability_entries_in_group": get_liability_entries_in_group,
    "get_liability_amount": get_liability_amount,
    # red-herring helper
    "sum_all_liabilities_for_plan": sum_all_liabilities_for_plan,
}