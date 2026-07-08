"""tools_augmented.py

High-level abstraction layer for the *augmented* synthetic finance database
created by `synthetic_db_generator_augmented.py`.

The schema is intentionally more granular than in the basic environment –
key facts are scattered across several tables:

    issuers             issuer_id  →  name
    bonds               bond_id    →  issuer_id, bond_name, maturity, …
    bond_terms          term_id    →  bond_id, version, annual_rate_pct, payment_frequency
    bond_outstanding    obs_id     →  bond_id, as_of_date, principal_mil
    misc_cash_flows     …          →  noise only, never needed for the answer

The tool set below **does not expose raw SQL**.  Each function wraps a
specific query so that an LLM agent must chain several calls – e.g. locate
issuer → enumerate bonds → obtain the latest terms → fetch the most‐recent
principal balance – before it can compute the periodic coupon payment.
"""
from __future__ import annotations

import sqlite3
from datetime import date
from typing import List, Tuple, Any, Optional

# Path to the database file.  The evaluation harness will ensure that the
# augmented generator has produced this file before the agent starts.
DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers
###############################################################################

def _fetch_one(query: str, params: Tuple[Any, ...] = ()) -> Optional[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple[Any, ...] = ()) -> List[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public-facing tools – available to the agent
###############################################################################

def search_issuers(keyword: str) -> List[Tuple[int, str]]:
    """Return all issuers whose *name* contains the given keyword (case-insensitive).

    Output: list of tuples (issuer_id, name) sorted alphabetically.
    """
    rows = _fetch_all(
        """
        SELECT issuer_id, name
        FROM issuers
        WHERE lower(name) LIKE lower(?)
        ORDER BY name
        """,
        (f"%{keyword}%",),
    )
    return [(int(r[0]), str(r[1])) for r in rows]


def list_bonds_for_issuer(issuer_id: int) -> List[Tuple[int, str]]:
    """List all bonds (bond_id, bond_name) for a given issuer_id."""
    rows = _fetch_all(
        """
        SELECT bond_id, bond_name
        FROM bonds
        WHERE issuer_id = ?
        ORDER BY bond_id
        """,
        (issuer_id,),
    )
    return [(int(r[0]), str(r[1])) for r in rows]


def get_latest_term_version(bond_id: int) -> int:
    """Return the *highest* version number present in bond_terms for the bond."""
    row = _fetch_one(
        "SELECT MAX(version) FROM bond_terms WHERE bond_id = ?", (bond_id,)
    )
    if row is None or row[0] is None:
        raise ValueError(f"No terms found for bond_id {bond_id}")
    return int(row[0])


def get_coupon_rate_percent(bond_id: int, version: int | None = None) -> float:
    """Return annual coupon rate (percentage) for the specified bond/version.

    If *version* is None, the most-recent version is automatically selected.
    """
    if version is None:
        version = get_latest_term_version(bond_id)
    row = _fetch_one(
        """
        SELECT annual_rate_pct
        FROM bond_terms
        WHERE bond_id = ? AND version = ?
        """,
        (bond_id, version),
    )
    if row is None:
        raise ValueError(f"Terms not found for bond_id {bond_id} version {version}")
    return float(row[0])


def get_payment_frequency(bond_id: int, version: int | None = None) -> str:
    """Return payment frequency string (e.g. 'semi-annual')."""
    if version is None:
        version = get_latest_term_version(bond_id)
    row = _fetch_one(
        """
        SELECT payment_frequency
        FROM bond_terms
        WHERE bond_id = ? AND version = ?
        """,
        (bond_id, version),
    )
    if row is None:
        raise ValueError(f"Terms not found for bond_id {bond_id} version {version}")
    return str(row[0])


def get_latest_principal_millions(bond_id: int) -> float:
    """Return the *latest* principal outstanding (in millions) for the bond."""
    row = _fetch_one(
        """
        SELECT principal_mil
        FROM bond_outstanding
        WHERE bond_id = ?
        ORDER BY as_of_date DESC
        LIMIT 1
        """,
        (bond_id,),
    )
    if row is None:
        raise ValueError(f"No outstanding data for bond_id {bond_id}")
    return float(row[0])


def compute_periodic_interest_payment(bond_id: int) -> float:
    """High-level helper: coupon payment per period = P × r ÷ n.

    n is derived from payment_frequency:
        - 'annual' → 1
        - 'semi'   → 2
        - 'quarter'→ 4
        - default  → 1 (fallback)
    """
    principal = get_latest_principal_millions(bond_id)
    rate_pct = get_coupon_rate_percent(bond_id)
    freq = get_payment_frequency(bond_id).lower()

    if "semi" in freq:
        periods = 2
    elif "quarter" in freq:
        periods = 4
    elif "annual" in freq:
        periods = 1
    else:
        periods = 1  # catch-all

    return principal * (rate_pct / 100.0) / periods

###############################################################################
# Additional *noise* tools – they look tempting but are useless for the exam
###############################################################################

def get_misc_cash_flows(bond_id: int, limit: int = 3) -> List[Tuple[str, float, str]]:
    """Return an arbitrary subset of rows from misc_cash_flows (date, amount, desc)."""
    rows = _fetch_all(
        """
        SELECT cf_date, amount_mil, description
        FROM misc_cash_flows
        WHERE bond_id = ?
        ORDER BY RANDOM()
        LIMIT ?
        """,
        (bond_id, limit),
    )
    return [(str(r[0]), float(r[1]), str(r[2])) for r in rows]


def list_all_bond_ids() -> List[int]:
    """Return *every* bond_id in the database (unordered).  Mostly noise."""
    rows = _fetch_all("SELECT bond_id FROM bonds")
    return [int(r[0]) for r in rows]
