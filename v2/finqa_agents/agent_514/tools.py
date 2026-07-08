import os
import sqlite3
from typing import Dict, List, Tuple

"""
High-level helper functions ("tools") that can be used by an agent to
retrieve the information required to compute Devon Energy’s *total proved
reserves* for a given year.  The tools intentionally expose **only** the
minimum pieces of information required so that an agent must combine them
in multiple steps (at least two hops) to reach the final answer.

Underlying storage: a SQLite database created by `synthetic_db_generator.py`.
The path can be overridden via the environment variable `FINANCE_DB_PATH`; if
not set, the default `synthetic_finance.db` in the current working directory
is used.
"""

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *new* SQLite connection to the finance database."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
#  Primary tools that an LLM-based agent can call
# ---------------------------------------------------------------------------

def get_pud_reserves_total(year: int) -> float:
    """Return the **total** proved-undeveloped reserves (in MMBOE) for *year*.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2015).

    Returns
    -------
    float
        Volume expressed in millions of barrels of oil equivalent (MMBOE).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT volume_mmboe FROM pud_reserves WHERE year = ? AND region = 'Total'",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No PUD-reserve data for year {year} (Total).")
        return float(row[0])


def get_pud_reserves_by_region(year: int) -> Dict[str, float]:
    """Return a mapping of *region -> PUD volume* (MMBOE) for *year*.

    The entry with region = "Total" is **excluded** so that an agent can, if
    desired, compute the total by aggregation.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT region, volume_mmboe FROM pud_reserves WHERE year = ? AND region <> 'Total'",
            (year,),
        )
        rows: List[Tuple[str, float]] = cur.fetchall()
    return {region: float(vol) for region, vol in rows}


def get_percentage_pud_to_total(year: int) -> float:
    """Return the percentage that *proved-undeveloped* reserves represent of **total** proved reserves for *year*.

    For example, if the narrative says "year-end 2015 balance represents 17% of
    total proved reserves", then calling this tool with `year=2015` returns
    `17.0`.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT percentage FROM pud_percentage WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No percentage data for year {year}.")
        return float(row[0])


# ---------------------------------------------------------------------------
#  (Optional) helper tool that is *not* strictly necessary but may be useful
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a list of years for which any PUD-reserve entries exist."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM pud_reserves ORDER BY year")
        return [int(row[0]) for row in cur.fetchall()]