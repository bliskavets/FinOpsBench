"""tools_augmented.py

Augmented tool-set that allows an agent to retrieve the information that is
needed to work out the solution, but in several hops.  All functions return
primitive Python objects (floats, lists, dicts) so that they can be easily
serialised by the smol-agents runtime.

Only the functions declared in the PUBLIC_TOOLS list at the bottom of the file
will be exposed to the agent.  Everything else is considered internal
implementation detail.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict

###########################################################################
# Path helpers                                                            #
###########################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###########################################################################
# Internal helpers (NOT exposed)                                          #
###########################################################################

def _get_ro_connection() -> sqlite3.Connection:
    """Open the SQLite database in read-only mode so tools are side-effect free."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _query_one(sql: str, params: tuple = ()) -> float:
    with _get_ro_connection() as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned zero rows; params = " + str(params))
        return float(row[0])

###########################################################################
# Public tools made available to the agent                                #
###########################################################################


def get_revenue(year: int) -> float:
    """Return the company’s net revenue (in millions) for a given *year*.

    Parameters
    ----------
    year : int
        Fiscal year, e.g. 2009 or 2010.

    Returns
    -------
    float
        Revenue amount in millions of USD.
    """
    return _query_one("SELECT amount_millions FROM revenues WHERE year = ?;", (year,))


def list_revenue_years() -> List[int]:
    """List all years for which revenue entries exist."""
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT year FROM revenues ORDER BY year;")
        return [int(row[0]) for row in cur.fetchall()]


def search_variance_factor(keyword: str) -> List[Dict[str, str]]:
    """Fuzzy search variance-factor *description* using a case-insensitive LIKE.

    The tool is purposely non-deterministic regarding the number of rows so the
    agent needs to inspect the return value before deciding the correct id to
    use in a later step.

    Parameters
    ----------
    keyword : str
        Keyword (or part thereof) to look for in the description column.

    Returns
    -------
    list[dict]
        Each dict has keys: id, description, category.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """SELECT id, description, category FROM variance_factors
                 WHERE description LIKE '%' || ? || '%' COLLATE NOCASE;""",
            (keyword,),
        )
        return [dict(id=row[0], description=row[1], category=row[2]) for row in cur.fetchall()]


def list_factors_by_category(category: str) -> List[str]:
    """Return a list of factor *ids* belonging to a given *category* (e.g. "pricing")."""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            "SELECT id FROM variance_factors WHERE category = ? ORDER BY id;", (category,)
        )
        return [row[0] for row in cur.fetchall()]


def get_factor_amount(factor_id: str) -> float:
    """Return the variance amount (in millions) for a given factor *id*."""
    return _query_one(
        "SELECT amount_millions FROM variance_factors WHERE id = ?;", (factor_id,)
    )

# ---------------------------------------------------------------------- #
# Keep a list of public callables so the agent interface can introspect  #
# ---------------------------------------------------------------------- #

PUBLIC_TOOLS = [
    get_revenue,
    list_revenue_years,
    search_variance_factor,
    list_factors_by_category,
    get_factor_amount,
]

# The smol-agents framework will inspect globals() to extract the tools, but we
# export them explicitly to avoid any confusion for static tooling.
__all__ = [t.__name__ for t in PUBLIC_TOOLS]
