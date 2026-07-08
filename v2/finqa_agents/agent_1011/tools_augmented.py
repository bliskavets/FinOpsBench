"""
Tools module for the *augmented* synthetic finance environment.
----------------------------------------------------------------
The functions exposed here are the **only** API surface that a language-model
agent is allowed to interact with when it reasons over the augmented SQLite
DB (created by `synthetic_db_generator_augmented.py`).

Design goals:
1.  Keep the primitives granular so that multi-hop reasoning is required.
2.  Add a moderate amount of “noise” / distraction (extra tools & data) – an
    incautious agent might choose an irrelevant lease or company and reach an
    incorrect conclusion.
3.  Provide at least one *generic* helper (`compute_percentage`) that can be
    reused for many numerical tasks, not just the one in the benchmark.

NOTE:  All monetary values are stored in *thousands of USD* (e.g. the integer
       472429 represents 472,429,000 USD).
"""

from typing import List, Optional
import sqlite3
import os

# ---------------------------------------------------------------------------
# Configuration – pick up DB path from environment but fall back to default.
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _conn_ro() -> sqlite3.Connection:
    """Return a *read-only* connection to the augmented synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _company_id(company_name: str) -> Optional[int]:
    """Translate a *company name* into its internal `company_id`."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT company_id
              FROM companies
             WHERE LOWER(name) = LOWER(?)
            """,
            (company_name.strip(),),
        )
        row = cur.fetchone()
        return row[0] if row else None


def _lease_id(company_id: int, lease_name: str) -> Optional[int]:
    """Translate a (company, lease name) pair into the internal `lease_id`."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT lease_id
              FROM leases
             WHERE company_id = ?
               AND LOWER(lease_name) = LOWER(?)
            """,
            (company_id, lease_name.strip()),
        )
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# Public tools – exposed for the reasoning agent
# ---------------------------------------------------------------------------

# 1) Exploration helpers -----------------------------------------------------

def list_all_company_names() -> List[str]:
    """Return a list of *all* company names present in the database."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def list_lease_names_for_company(company_name: str) -> List[str]:
    """Return the names of leases that belong to the given company.

    Parameters
    ----------
    company_name : str
        The official name of the company (case-insensitive).
    """
    cid = _company_id(company_name)
    if cid is None:
        raise ValueError(f"Company not found: {company_name}")

    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT lease_name
              FROM leases
             WHERE company_id = ?
             ORDER BY lease_name
            """,
            (cid,),
        )
        return [row[0] for row in cur.fetchall()]


# 2) Numeric primitives ------------------------------------------------------

def get_total_future_minimum_lease_payments(company_name: str, lease_name: str) -> int:
    """Return *total* future minimum lease payments for the specified lease.

    Value is returned as **integer thousands of USD**.
    """
    cid = _company_id(company_name)
    if cid is None:
        raise ValueError(f"Company not found: {company_name}")

    lid = _lease_id(cid, lease_name)
    if lid is None:
        raise ValueError(f"Lease not found for company '{company_name}': {lease_name}")

    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_future_minimum
              FROM lease_payment_totals
             WHERE lease_id = ?
            """,
            (lid,),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("Total future minimum lease payment not found in DB.")
        return row[0]


def get_interest_component_of_lease(company_name: str, lease_name: str) -> int:
    """Return the *interest* component embedded in the future lease payments.

    Value is returned as **integer thousands of USD**.
    """
    cid = _company_id(company_name)
    if cid is None:
        raise ValueError(f"Company not found: {company_name}")

    lid = _lease_id(cid, lease_name)
    if lid is None:
        raise ValueError(f"Lease not found for company '{company_name}': {lease_name}")

    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_thousand
              FROM lease_payment_components
             WHERE lease_id = ?
               AND LOWER(component_type) = 'interest'
            """,
            (lid,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Interest component not found in DB.")
        return row[0]


# 3) Generic math helper -----------------------------------------------------

def compute_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Return `part / whole` expressed as a percentage string.

    Example
    -------
    >>> compute_percentage(209895, 472429)
    '44.4%'
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator 0.")
    percent = (part / whole) * 100.0
    return f"{percent:.{precision}f}%"


# 4) Additional *decoy* helpers (not required for the correct answer) --------

def get_present_value_of_lease(company_name: str, lease_name: str) -> int:
    """Return the *present value* of net minimum lease payments (noise)."""
    cid = _company_id(company_name)
    if cid is None:
        raise ValueError(f"Company not found: {company_name}")
    lid = _lease_id(cid, lease_name)
    if lid is None:
        raise ValueError(f"Lease not found: {lease_name}")
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT present_value_minimum
              FROM lease_payment_totals
             WHERE lease_id = ?
            """,
            (lid,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Present value not found in DB.")
        return row[0]


# ---------------------------------------------------------------------------
# Public export list – makes tool discovery explicit.
# ---------------------------------------------------------------------------
__all__ = [
    "list_all_company_names",
    "list_lease_names_for_company",
    "get_total_future_minimum_lease_payments",
    "get_interest_component_of_lease",
    "compute_percentage",
    # decoy / extra
    "get_present_value_of_lease",
]
