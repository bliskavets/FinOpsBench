"""tools_augmented.py

High-level, human-readable helpers that sit **on top** of the augmented
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.

The objective of this module is two-fold:
1. Expose just enough functionality for a language-model agent to derive the
   utilisation of any credit facility in the database, **without** granting
   raw SQL access.
2. Provide additional, seemingly-plausible tools that are *not* required to
   answer the task so that the reasoning space becomes noisier.

All monetary amounts are expressed in *millions* of U.S. dollars (MUSD).
Dates are ISO-formatted strings (YYYY-MM-DD).
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"


def _ro_conn() -> sqlite3.Connection:  # helper – read-only connection
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Entity discovery helpers (multi-hop entry point)
# ---------------------------------------------------------------------------

def find_entity_ids_by_name_fragment(fragment: str) -> List[int]:
    """Return IDs of entities whose *entity_name* contains *fragment* (case-insensitive)."""
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id FROM entities
        WHERE LOWER(entity_name) LIKE '%' || LOWER(?) || '%'
        ORDER BY id
        """,
        (fragment,),
    )
    rows = [int(r[0]) for r in cur.fetchall()]
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Facility discovery helpers
# ---------------------------------------------------------------------------

def list_facilities_for_entity(entity_id: int) -> List[Tuple[int, str]]:
    """Return *(facility_id, facility_name)* for all facilities where *borrower_id = entity_id*."""
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, facility_name
        FROM credit_facilities
        WHERE borrower_id = ?
        ORDER BY id
        """,
        (entity_id,),
    )
    rows = [(int(r[0]), str(r[1])) for r in cur.fetchall()]
    conn.close()
    return rows


def search_facility_by_alias(alias_fragment: str) -> List[Tuple[int, str]]:
    """Return facilities whose *alias_text* contains *alias_fragment* (case-insensitive)."""
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.id, c.facility_name
        FROM credit_facilities c
        JOIN facility_aliases fa ON fa.facility_id = c.id
        WHERE LOWER(fa.alias_text) LIKE '%' || LOWER(?) || '%'
        GROUP BY c.id, c.facility_name
        ORDER BY c.id
        """,
        (alias_fragment,),
    )
    rows = [(int(r[0]), str(r[1])) for r in cur.fetchall()]
    conn.close()
    return rows


def get_facility_commitment_musd(facility_id: int) -> float:
    """Total committed size of the credit facility (MUSD)."""
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute("SELECT commitment_musd FROM credit_facilities WHERE id = ?", (facility_id,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Facility id {facility_id} not found")
    return float(row[0])

# ---------------------------------------------------------------------------
# Utilisation component helpers
# ---------------------------------------------------------------------------

def get_letters_of_credit_musd(facility_id: int, as_of_date: str) -> float:
    """Outstanding letters of credit on *as_of_date* (MUSD)."""
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_musd FROM letters_of_credit
        WHERE facility_id = ? AND as_of_date = ?
        """,
        (facility_id, as_of_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No L/C data for facility {facility_id} on {as_of_date}")
    return float(row[0])


def get_loans_outstanding_musd(facility_id: int, as_of_date: str) -> float:
    """Outstanding drawn loans on *as_of_date* (MUSD)."""
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_musd FROM loans
        WHERE facility_id = ? AND as_of_date = ?
        """,
        (facility_id, as_of_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No loan data for facility {facility_id} on {as_of_date}")
    return float(row[0])

# ---------------------------------------------------------------------------
# Generic maths helpers (encourage multi-step reasoning)
# ---------------------------------------------------------------------------

def add_numbers(numbers: List[float]) -> float:
    """Return the arithmetic sum of all *numbers* provided."""
    return float(sum(numbers))


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return *numerator / denominator* formatted as a % string with *decimals* places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero to compute percentage")
    pct = round((numerator / denominator) * 100, decimals)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Distraction / noise helpers (never needed for the correct solution)
# ---------------------------------------------------------------------------

def get_fx_rate(ccy: str, as_of_date: str) -> Optional[float]:
    """Return the USD exchange rate for *ccy* on *as_of_date* (if available)."""
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rate_usd FROM fx_rates WHERE ccy = ? AND as_of_date = ?
        """,
        (ccy.upper(), as_of_date),
    )
    row = cur.fetchone()
    conn.close()
    return float(row[0]) if row else None
