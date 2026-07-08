"""tools_augmented.py

Extended toolkit that works with the *augmented* synthetic_finance.db.
The goal of this toolkit is to expose only high-level business questions,
forcing an agent to chain multiple calls (multi-hop reasoning) while still
being rich enough to lead to the correct answer.

Every public function below is considered a **tool**.  Private helpers are
prefixed with an underscore and must not be used directly by an agent.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

###############################################################################
# Internal helpers (NOT tools)                                                #
###############################################################################
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_db(sql: str, params: Tuple | None = None):
    """Lightweight read-only DB helper."""
    params = params or ()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()


def _get_company_id(name: str) -> int:
    res = _query_db("SELECT id FROM company WHERE name = ?", (name,))
    if not res:
        raise ValueError(f"Unknown company name: {name}")
    return int(res[0][0])


###############################################################################
# Public API – Tools                                                          #
###############################################################################

def list_all_company_names() -> List[str]:
    """Return *every* company name present in the database (for distraction)."""
    rows = _query_db("SELECT name FROM company ORDER BY name")
    return [r[0] for r in rows]


def list_entergy_related_company_names() -> List[str]:
    """Return names of companies that belong to, or are operated by, Entergy.

    Logic: Any company whose name begins with the substring "entergy " OR the
    exact match "system energy" is considered part of the Entergy system.
    """
    rows = _query_db(
        """
        SELECT name FROM company
        WHERE name LIKE 'entergy %' OR name = 'system energy'
        ORDER BY name
        """
    )
    return [r[0] for r in rows]


def get_company_fuel_capabilities(company_name: str) -> Dict[str, float]:
    """Return a mapping {fuel_type_name -> MW} for the specified company.

    Total capability is NOT directly stored; an agent must aggregate this
    dictionary if it wants a total figure.
    """
    cid = _get_company_id(company_name)
    rows = _query_db(
        """
        SELECT ft.name, c.mw
        FROM capability AS c
        JOIN fuel_type AS ft ON ft.id = c.fuel_type_id
        WHERE c.company_id = ?
        """,
        (cid,),
    )
    return {fuel: float(mw) for fuel, mw in rows}


def get_company_capability_for_fuel(company_name: str, fuel_type: str) -> float:
    """Return the capability (MW) for a *specific* fuel type at a company.
    If the company has no units of that fuel, 0.0 is returned.
    """
    cid = _get_company_id(company_name)
    rows = _query_db(
        """
        SELECT c.mw
        FROM capability AS c
        JOIN fuel_type AS ft ON ft.id = c.fuel_type_id
        WHERE c.company_id = ? AND ft.name = ?
        """,
        (cid, fuel_type),
    )
    return float(rows[0][0]) if rows else 0.0


def list_supported_fuel_types() -> List[str]:
    """Return the universe of fuel types found in the DB (may include distractors)."""
    rows = _query_db("SELECT name FROM fuel_type ORDER BY name")
    return [r[0] for r in rows]


def sum_values(numbers: List[float]) -> float:
    """Utility tool – return the arithmetic sum of a collection of floats."""
    return float(sum(numbers))


def calculate_percentage(numerator: float, denominator: float) -> str:
    """Convert *numerator/denominator* into a percent string with one decimal.

    Example: ``calculate_percentage(50, 200)`` → ``"25.0%"``.
    Raises ZeroDivisionError if denominator is 0.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation is 0")
    pct = (numerator / denominator) * 100.0
    return f"{pct:.1f}%"

###############################################################################
# Distraction / Non-essential tools – could mislead an agent                  #
###############################################################################

def list_company_franchise_regions(company_name: str) -> List[str]:
    """Return regions where the company holds a franchise (irrelevant)."""
    cid = _get_company_id(company_name)
    rows = _query_db("SELECT DISTINCT region FROM franchise WHERE company_id = ?", (cid,))
    return [r[0] for r in rows]


def get_projected_summer_peak(company_name: str, year: int) -> float:
    """Return the projected summer peak MW for a given company and year (noise)."""
    cid = _get_company_id(company_name)
    rows = _query_db(
        "SELECT summer_peak_mw FROM load_projection WHERE company_id = ? AND year = ?",
        (cid, year),
    )
    return float(rows[0][0]) if rows else 0.0
