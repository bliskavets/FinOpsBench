import sqlite3
from typing import List, Tuple, Union

"""
Augmented toolset that exposes higher-level abstractions sitting on top of the
normalised synthetic_finance.db produced by `synthetic_db_generator_augmented`.
None of the functions allows raw SQL.  Instead, each call performs a narrowly
scoped query so that an LLM agent must compose several calls (multi-hop) to
obtain the final answer.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exported)                                             #
###############################################################################

def _fetch_one(query: str, params: tuple) -> Union[int, str, None]:
    """Run a query that should return a single row / column and fetch the first
    cell.  Returns None if there is no matching row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None


def _fetch_all(query: str, params: tuple) -> List[Tuple]:
    """Run a query and fetch *all* rows (useful for list-like helpers)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

###############################################################################
# Public tool functions                                                       #
###############################################################################

def get_lessee_id(lessee_name: str) -> int:
    """Return the primary-key ID for the given lessee name.

    Example:
        >>> get_lessee_id("Entergy Louisiana")  # → 1 (in the synthetic DB)
    """
    q = "SELECT id FROM lessees WHERE name = ?"
    result = _fetch_one(q, (lessee_name,))
    if result is None:
        raise ValueError(f"Lessee '{lessee_name}' not found in database.")
    return int(result)


def list_units_for_lessee(lessee_name: str) -> List[str]:
    """List the generating-unit names that belong to a particular lessee."""
    lessee_id = get_lessee_id(lessee_name)
    q = "SELECT name FROM generating_units WHERE lessee_id = ?"
    rows = _fetch_all(q, (lessee_id,))
    return [r[0] for r in rows]


def get_contract_id(lessee_name: str, unit_name: str) -> int:
    """Return the lease_contracts.id that corresponds to the (lessee, unit)
    pair.  The function expects *exact* matches for both names.  If multiple
    contracts exist (e.g. in the future), the first one found is returned.
    """
    q = (
        "SELECT lc.id FROM lease_contracts lc "
        "JOIN generating_units gu ON gu.id = lc.unit_id "
        "JOIN lessees l ON l.id = gu.lessee_id "
        "WHERE l.name = ? AND gu.name = ? LIMIT 1"
    )
    result = _fetch_one(q, (lessee_name, unit_name))
    if result is None:
        raise ValueError("No contract found for the provided lessee / unit name.")
    return int(result)


def get_minimum_lease_payment(contract_id: int, payment_year: str) -> int:
    """Return *minimum lease payment* (in thousands of USD) for the specified
    contract_id and payment_year bucket (e.g. '2004', 'total')."""
    q = (
        "SELECT amount_thousands FROM payment_schedule "
        "WHERE contract_id = ? AND payment_year = ?"
    )
    result = _fetch_one(q, (contract_id, payment_year))
    if result is None:
        raise ValueError("No payment schedule row matches the supplied keys.")
    return int(result)


# ------- Distractor / supplementary tools (not necessary for correct answer)

def get_interest_component(contract_id: int, payment_year: str) -> int:
    """Return the *interest* component for the lease obligation (noise tool).
    Although not needed to solve the target question, an agent might call this
    erroneously.  Function signature mirrors `get_minimum_lease_payment`."""
    q = (
        "SELECT amount_thousands FROM interest_schedule "
        "WHERE contract_id = ? AND payment_year = ?"
    )
    result = _fetch_one(q, (contract_id, payment_year))
    if result is None:
        raise ValueError("No interest schedule row matches the supplied keys.")
    return int(result)


# Public export list (what the agent will actually see)
__all__ = [
    "get_lessee_id",
    "list_units_for_lessee",
    "get_contract_id",
    "get_minimum_lease_payment",
    "get_interest_component",
]