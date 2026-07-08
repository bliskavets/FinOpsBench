"""
Augmented toolset for interacting with the synthetic finance DB created by
`synthetic_db_generator_augmented.py`.

Compared with the minimal tool file (tools.py) this version exposes a richer
surface — some functions are genuinely useful to solve the task (computing the
company-wide total proved reserves for year-end 2015) while others are pure
noise or only indirectly helpful.  The idea is to force an agent to chain a
few calls together and to decide which information actually matters.

All volumes are expressed in *MMBOE* (million barrels of oil equivalent)
unless stated otherwise.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

###############################################################################
#  Internal helpers
###############################################################################

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    """Return a *new* sqlite3 connection to the finance database."""
    return sqlite3.connect(_DB_PATH)

###############################################################################
#  Public tool functions (LLM-callable)
###############################################################################


def list_regions() -> List[str]:
    """Return the list of region names that exist in the database.

    Example output: `["US", "Canada", "International"]`
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM regions ORDER BY id")
        return [row[0] for row in cur.fetchall()]


def list_categories() -> List[str]:
    """Return the reserve categories tracked in `reserve_summary`.

    The database currently stores *PUD* (proved undeveloped), *PD* (proved
    developed) and *TOTAL*, but callers should not hard-code that knowledge.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT category FROM reserve_summary ORDER BY category")
        return [row[0] for row in cur.fetchall()]


def get_reserve_volume(year: int, region: str, category: str) -> float:
    """Return the reserve *volume* for a given (year, region, category).

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2015)
    region : str
        Region name (case sensitive to DB content, e.g. "US")
    category : str
        Reserve category (e.g. "PUD", "PD", "TOTAL")
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT rs.volume
              FROM reserve_summary rs
              JOIN regions r ON r.id = rs.region_id
             WHERE rs.year = ? AND r.name = ? AND rs.category = ?
            """,
            (year, region, category.upper()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data for year={year}, region='{region}', category='{category}'."
            )
        return float(row[0])


def get_pud_percentage(year: int) -> float:
    """Return the percentage that the *PUD* balance represents of the TOTAL proved
    reserves for *year*.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT pct_of_total FROM pud_percentage WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No PUD-percentage entry for year {year}.")
        return float(row[0])

###############################################################################
#  Distraction / auxiliary tools (not required to answer the core question)
###############################################################################


def get_reserve_movements(year: int, region: str) -> Dict[str, float]:
    """Return PUD movement reconciliation entries for a region in *year*.

    Example return value:
        {"extensions": 12.0, "price_revisions": -17.5, ...}

    *This data is *not* needed to compute total proved reserves but may look
    tempting to an agent that does not carefully plan its steps.*
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT m.movement, m.volume
              FROM reserve_movements m
              JOIN regions r ON r.id = m.region_id
             WHERE m.year = ? AND r.name = ?
            """,
            (year, region),
        )
        rows: List[Tuple[str, float]] = cur.fetchall()
    return {mv: float(vol) for mv, vol in rows}


###############################################################################
#  Convenience wrappers (optional)
###############################################################################


def get_total_pud(year: int) -> float:
    """Compute the *company-wide* PUD volume for *year* by summing across all regions.

    This is a thin helper around `get_reserve_volume` + `list_regions`.  It is
    **not** strictly necessary (an agent can perform the summation on its own)
    but can simplify reference code.
    """
    total = 0.0
    for region in list_regions():
        try:
            vol = get_reserve_volume(year, region, "PUD")
            total += vol
        except ValueError:
            # Region might not track PUD for that year → ignore
            pass
    return total
