import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
A richer set of abstractions for interacting with the *augmented* synthetic_finance.db
that was produced by `synthetic_db_generator_augmented.py`.

The schema is intentionally split across several related tables so that an agent
needs to perform multiple hops (discover contracts ➜ look-up volumes ➜ aggregate ➜
compute ratio) in order to answer questions about total hedge volumes.

Only the high-level, *safe* helper functions defined in this file should be used by
an agent.  No direct SQL access is exposed.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _open_conn():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {_DB_PATH}. Make sure the generator has been executed."
        )
    return sqlite3.connect(str(_DB_PATH))


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = _open_conn()
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    rows = _fetch_all(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# TOOL FUNCTIONS (exported)
# ---------------------------------------------------------------------------


def list_years_with_fuel_hedges() -> List[int]:
    """Return every year for which at least one fuel-hedge contract exists (sorted)."""
    rows = _fetch_all("SELECT DISTINCT year FROM fuel_hedge_contracts ORDER BY year;")
    return [r[0] for r in rows]


def list_fuel_hedge_contracts(year: int) -> List[str]:
    """Given a year, return all contract IDs that correspond to fuel hedges for that year."""
    rows = _fetch_all(
        "SELECT contract_id FROM fuel_hedge_contracts WHERE year = ? ORDER BY contract_id;",
        (year,),
    )
    return [r[0] for r in rows]


def get_hedged_gallons(contract_id: str) -> int:
    """Return the number of gallons hedged that are linked to a particular contract ID."""
    row = _fetch_one(
        "SELECT gallons_hedged FROM fuel_hedge_volumes WHERE contract_id = ?;",
        (contract_id,),
    )
    if row is None:
        raise ValueError(f"Contract ID '{contract_id}' not found in fuel_hedge_volumes table.")
    return row[0]


# ------------------------------ Distractor Tools ---------------------------

def list_recycling_contracts(year: int) -> List[str]:
    """Return IDs of recycling-commodity hedge contracts for the supplied year (for exploration)."""
    rows = _fetch_all(
        "SELECT contract_id FROM recycling_hedge_contracts WHERE year = ? ORDER BY contract_id;",
        (year,),
    )
    return [r[0] for r in rows]


def get_counterparty_name(counterparty_id: str) -> Optional[str]:
    """Given a counterparty ID, return its human-readable name (may be useful context)."""
    row = _fetch_one(
        "SELECT name FROM counterparties WHERE counterparty_id = ?;",
        (counterparty_id,),
    )
    return row[0] if row else None


# -------------------------- Generic math helper ---------------------------

def calculate_ratio(numerator: float, denominator: float, precision: int = 2) -> float:
    """Return the ratio (numerator / denominator) rounded to the requested precision."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a ratio.")
    factor = 10 ** precision
    return round(numerator / denominator, precision)
