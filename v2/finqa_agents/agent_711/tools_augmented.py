"""tools_augmented.py
-------------------------------------------------
Higher-level helper functions ("tools") that an LLM
agent can invoke when interacting with the augmented
synthetic_finance.db created by synthetic_db_generator_augmented.py.

The agent is **not** given direct SQL access.  Instead,
a set of abstractions is provided.  In order to obtain
the value required to answer the target question the
agent must:
    1. Resolve a human-friendly alias (e.g. "other_uci")
       to a numeric component_id.              ↩︎ 1st hop
    2. Query the year-end balances for two years          
       via that component_id.                   ↩︎ 2nd/3rd hops
    3. Compute the arithmetic difference between the     
       two balances.                            ↩︎ 4th hop

Additional utility / red-herring tools are included so
that the agent has a larger action space.
"""
from __future__ import annotations

import sqlite3
from typing import List, Dict, Any, Tuple

# ----------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent directly
# ----------------------------------------------------------------------------
_DB_PATH: str = "synthetic_finance.db"

def _query_db(sql: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Run a read-only query against the SQLite database and return rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ----------------------------------------------------------------------------
# Public tools
# ----------------------------------------------------------------------------

def list_all_ci_aliases() -> List[str]:
    """Return every alias found in ci_component_aliases.

    Useful for an exploratory step where the agent first discovers which
    aliases exist before drilling down to balances.
    """
    rows = _query_db("SELECT alias FROM ci_component_aliases ORDER BY alias;")
    return [r[0] for r in rows]


def get_component_id_from_alias(alias: str) -> int:
    """Convert a human-friendly component alias into its numeric id.

    Parameters
    ----------
    alias : str
        An alias present in ci_component_aliases (e.g. "other_uci").

    Returns
    -------
    int
        The corresponding component_id.  Raises ValueError if no mapping
        exists.
    """
    rows = _query_db(
        "SELECT component_id FROM ci_component_aliases WHERE alias = ?;", (alias,)
    )
    if not rows:
        raise ValueError(f"Unknown alias: {alias}")
    return int(rows[0][0])


def get_balance_by_component_id(component_id: int, year: int) -> int:
    """Fetch the balance (in millions) for a given component in a given year."""
    rows = _query_db(
        """
        SELECT balance FROM ci_balances
         WHERE component_id = ? AND fiscal_year = ?;
        """,
        (component_id, year),
    )
    if not rows:
        raise ValueError(
            f"No balance found for component_id={component_id} in year={year}."
        )
    return int(rows[0][0])


def calculate_net_change(later_amount: int, earlier_amount: int) -> int:
    """Return later_amount minus earlier_amount (simple arithmetic helper)."""
    return later_amount - earlier_amount

# ---------------------------------------------------------------------------
# Distraction / ancillary tools (increase branching factor)
# ---------------------------------------------------------------------------

def list_financial_metrics(year: int) -> Dict[str, float]:
    """Return a mapping of metric → value for the requested year.

    These figures are *not* required for the main task but could entice
    an unwary agent to pursue irrelevant paths.
    """
    rows = _query_db(
        "SELECT metric, value FROM financial_metrics WHERE fiscal_year = ?;",
        (year,),
    )
    return {metric: float(value) for metric, value in rows}


# Re-export the public helpers that form the toolset an agent can call.
__all__ = [
    "list_all_ci_aliases",
    "get_component_id_from_alias",
    "get_balance_by_component_id",
    "calculate_net_change",
    "list_financial_metrics",  # red-herring tool
]
