"""tools_augmented.py

Extended tool-set for the *augmented* synthetic finance environment.  All
functions are thin wrappers around the underlying SQLite database that return
small pieces of information an agent might combine in several steps to solve
the task.

Design decisions
----------------
1.  The most useful path to the answer requires at least two hops:
        (a)   obtain – and *aggregate* – all Tier-1-Common components for
              year 2013 to reconstruct the total CET1 amount (151 202 m);
        (b)   obtain the current Tier-1-Common ratio (9.4 %) reported under
              the Basel III Standardised approach for 2013;
        (c)   obtain the minimum regulatory CET1 ratio (6.5 %);
        (d)   scale the amount from (a) by the ratio-change.
    The helper functions below expose exactly the granular data required for
    each sub-step – never the final answer directly – so the agent must decide
    how to combine them.

2.  A few distracting/decoy tools are included.  They return plausible but
    irrelevant information (leverage ratio, total-capital ratio, etc.).
"""

from pathlib import Path
import sqlite3
from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# Internal helpers – not meant to be called by the agent
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = () ):  # -> Any
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results")
        return row[0]

# ---------------------------------------------------------------------------
# Capital component related tools
# ---------------------------------------------------------------------------

def list_tier1_common_components(year: int) -> List[Tuple[str, int]]:
    """Return a list of (component_name, amount_mn) that feed CET1/Tier-1 Common
    equity for the supplied fiscal *year* (Basel III approach only).
    Components flagged *is_tier1 = 1* in the database are returned in the order
    they were inserted.  Negative amounts indicate deductions.
    """
    return _fetchall(
        """
        SELECT component, amount_mn
        FROM   capital_components
        WHERE  year = ? AND approach = 'Basel III' AND is_tier1 = 1
        ORDER  BY id;
        """,
        (year,),
    )


def get_capital_component_amount(year: int, component_name: str) -> int:
    """Return the amount (in millions) of a *single* capital component for the
    specified fiscal *year*.
    Useful when an agent wants to add components one-by-one instead of using
    the bulk list.
    """
    return _fetchone(
        """
        SELECT amount_mn
        FROM   capital_components
        WHERE  year = ? AND component = ? AND approach = 'Basel III';
        """,
        (year, component_name),
    )


# ---------------------------------------------------------------------------
# Ratio related tools
# ---------------------------------------------------------------------------

def get_ratio(year: int, approach: str, ratio_type: str) -> float:
    """Return the *value_pct* for a given combination of *year*, *approach* and
    *ratio_type* (e.g. 2013 / Basel3_Standardised / Tier1Common => 9.4).
    """
    return _fetchone(
        """
        SELECT value_pct
        FROM   ratios
        WHERE  year = ? AND approach = ? AND ratio_type = ?;
        """,
        (year, approach, ratio_type),
    )


def get_minimum_regulatory_ratio(ratio_type: str) -> float:
    """Return the minimum regulatory ratio (percent) for a given *ratio_type*
    according to the *BaselIII_min_well_capitalized* standard.  Other standards
    exist in the table but are ignored by this helper.
    """
    return _fetchone(
        """
        SELECT min_ratio_pct
        FROM   regulatory_standards
        WHERE  standard_name = 'BaselIII_min_well_capitalized'
          AND  ratio_type = ?;
        """,
        (ratio_type,),
    )


# ---------------------------------------------------------------------------
# Risk-weighted assets – potential decoy information
# ---------------------------------------------------------------------------

def get_rwa(year: int, approach: str) -> int:
    """Return the risk-weighted assets (in millions) for *year* / *approach*.
    This information is *not* required to answer the main question but may look
    tempting to an agent.  Included to increase environment complexity.
    """
    return _fetchone(
        """
        SELECT rwa_mn
        FROM   risk_weighted_assets
        WHERE  year = ? AND approach = ?;
        """,
        (year, approach),
    )


# ---------------------------------------------------------------------------
# Miscellaneous / decoy tools
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return the fiscal years for which any capital data exist."""
    rows = _fetchall("SELECT DISTINCT year FROM capital_components ORDER BY year;")
    return [r[0] for r in rows]


def get_total_capital_ratio(year: int, approach: str) -> float:
    """Return the *Total Capital* ratio (percent) for the given context.
       (A distractor – not needed for the Tier-1 Common equity calculation.)"""
    return get_ratio(year, approach, "TotalCapital")
