import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

"""
A richer toolkit that sits on top of the **augmented** synthetic finance
SQLite database created by ``synthetic_db_generator_augmented.py``.

The goal is *not* to provide a one-click answer but to expose sufficiently
atomic building-blocks so that an agent must chain several calls in order to
obtain the required information.  Some helper utilities that could lure the
agent down irrelevant paths are included as well.
"""

DB_PATH = Path("synthetic_finance.db")

# ──────────────────────────────────────────────────────────────────────────
# Internal helpers – *not* exposed as tools                                 
# ──────────────────────────────────────────────────────────────────────────

def _connect_db():
    """Return a fresh SQLite connection (auto-commit mode)."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Did you run the augmented "
            "DB generator script?"
        )
    # Isolation level = None  -> autocommit
    return sqlite3.connect(DB_PATH, isolation_level=None)

# ──────────────────────────────────────────────────────────────────────────
# Public tools (agent-visible)                                              
# ──────────────────────────────────────────────────────────────────────────

# 1. Discovery helpers ────────────────────────────────────────────────────

def list_hedge_types() -> List[str]:
    """Return *all* hedge type names present in the DB.

    Example: ["foreign_currency", "interest_rate", "commodity", ...]
    """
    conn = _connect_db()
    try:
        cur = conn.execute("SELECT name FROM hedge_types ORDER BY name")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_contracts_for_type(hedge_type: str) -> List[str]:
    """Given a hedge *category* (type), list the contract names that
    belong to it.
    """
    conn = _connect_db()
    try:
        cur = conn.execute(
            """
            SELECT hc.name
            FROM   hedge_contracts hc
            JOIN   hedge_types ht ON ht.id = hc.type_id
            WHERE  ht.name = ?
            ORDER BY hc.name
            """,
            (hedge_type,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_years_for_contract(contract_name: str) -> List[int]:
    """Return the list of years for which *any* notional amount exists for
    the specified contract.  (Mostly a distraction helper.)"""
    conn = _connect_db()
    try:
        cur = conn.execute(
            """
            SELECT DISTINCT as_of_year
            FROM   hedge_positions hp
            JOIN   hedge_contracts hc ON hc.id = hp.contract_id
            WHERE  hc.name = ?
            ORDER BY as_of_year
            """,
            (contract_name,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()

# 2. Core data-access helpers ─────────────────────────────────────────────

def get_contract_notional_year(contract_name: str, year: int) -> Tuple[float, str]:
    """Return ``(value, unit)`` for *one* contract in *one* year.

    Raises ``ValueError`` if the pair does not exist.
    """
    conn = _connect_db()
    try:
        cur = conn.execute(
            """
            SELECT notional_value, unit
            FROM   hedge_positions hp
            JOIN   hedge_contracts hc ON hc.id = hp.contract_id
            WHERE  hc.name = ? AND hp.as_of_year = ?
            """,
            (contract_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No notional value for contract='{contract_name}', year={year}"
            )
        value, unit = row
        return float(value), unit.strip().lower()
    finally:
        conn.close()


# 3. Unit conversion helper ───────────────────────────────────────────────

def convert_to_billions(value: float, unit: str) -> float:
    """Convert *value* expressed in *unit* to **billions**.

    Accepts unit variants like "billion", "b", "million", "m" (case-insensitive).
    """
    unit_clean = unit.strip().lower()
    if unit_clean in {"billion", "b", "billions"}:
        return value
    if unit_clean in {"million", "m", "millions"}:
        return value / 1_000.0
    raise ValueError(f"Unsupported unit '{unit}' for conversion to billions.")


# 4. Aggregation helper (quality of life – *could* be skipped) ────────────

def aggregate_notional_for_type_year(hedge_type: str, year: int) -> float:
    """Return the *sum* of notionals (already converted to billions) for a
    given hedge category and year.

    This is a *convenience* wrapper that still depends on the lower-level
    primitives and therefore does not trivialise the task.
    """
    total = 0.0
    for contract in list_contracts_for_type(hedge_type):
        try:
            val, unit = get_contract_notional_year(contract, year)
        except ValueError:
            # Contract had no position that year; just skip
            continue
        total += convert_to_billions(val, unit)
    return total

# ──────────────────────────────────────────────────────────────────────────
# Distraction / decoy helpers (never needed for correct answer)             
# ──────────────────────────────────────────────────────────────────────────

def get_average_notional_for_type(hedge_type: str) -> float:
    """Return the multi-year *average* notional for a hedge type (billions).
    This is *not* required for the target question but looks tempting.
    """
    years_seen = set()
    total = 0.0
    for contract in list_contracts_for_type(hedge_type):
        for year in list_years_for_contract(contract):
            val, unit = get_contract_notional_year(contract, year)
            total += convert_to_billions(val, unit)
            years_seen.add(year)
    if not years_seen:
        raise ValueError("No data to average over.")
    return total / len(years_seen)

# Keep __all__ tidy – only export what we *want* the agent to see
__all__ = [
    "list_hedge_types",
    "list_contracts_for_type",
    "list_years_for_contract",
    "get_contract_notional_year",
    "convert_to_billions",
    "aggregate_notional_for_type_year",
    "get_average_notional_for_type",
]