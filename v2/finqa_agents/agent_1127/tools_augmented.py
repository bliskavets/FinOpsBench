import sqlite3
from typing import List, Tuple, Optional

"""
Augmented tool suite for interacting with the synthetic_finance.db produced by
synthetic_db_generator_augmented.py.

Tools intentionally expose only small, well-scoped pieces of information.  To
obtain the final answer an agent will need to compose several calls, e.g.:
   1) get_acquisition_id_by_name("Greenline Financial Technologies Acquisition")
   2) get_category_id_by_name("other assets including investment in tradehelm")
   3) get_allocation_amount(acq_id, cat_id)
   4) get_total_purchase_price(acq_id)
   5) (locally compute the percentage)

Additional helper utilities are included – some useful, some red-herrings – to
increase the environment’s branching factor and make tool selection less
trivial for an LLM agent.
"""

DB_PATH = "synthetic_finance.db"  # default path used by DB generator

# ---------------------------------------------------------------------------
# Internal helpers -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _run_single(query: str, params: Tuple) -> Optional[Tuple]:
    """Execute a SELECT that is expected to return at most one row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _run_fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool functions ------------------------------------------------------
# ---------------------------------------------------------------------------

def list_acquisitions() -> List[str]:
    """Return the names of all acquisitions present in the database."""
    rows = _run_fetchall("SELECT name FROM acquisitions ORDER BY id;")
    return [r[0] for r in rows]


def get_acquisition_id_by_name(name: str) -> int:
    """Map an acquisition *name* to its internal numeric id."""
    row = _run_single("SELECT id FROM acquisitions WHERE name = ?;", (name,))
    if row is None:
        raise ValueError(f"Acquisition '{name}' not found in database.")
    return int(row[0])


def get_total_purchase_price(acquisition_id: int) -> float:
    """Return total purchase price (in thousands) for the specified acquisition."""
    row = _run_single(
        "SELECT total_purchase_price FROM acquisitions WHERE id = ?;", (acquisition_id,)
    )
    if row is None:
        raise ValueError(f"Acquisition id {acquisition_id} not found.")
    return float(row[0])


def list_allocation_categories() -> List[str]:
    """Return all allocation category names available in the reference table."""
    rows = _run_fetchall("SELECT name FROM allocation_categories ORDER BY id;")
    return [r[0] for r in rows]


def get_category_id_by_name(category_name: str) -> int:
    """Map a *category name* to its numeric id used inside the DB."""
    row = _run_single(
        "SELECT id FROM allocation_categories WHERE name = ?;", (category_name,)
    )
    if row is None:
        raise ValueError(f"Allocation category '{category_name}' not found.")
    return int(row[0])


def get_allocation_amount(acquisition_id: int, category_id: int) -> float:
    """Return the amount (in thousands) for a specific (acquisition, category) pair."""
    row = _run_single(
        """
        SELECT amount
        FROM acquisition_allocation
        WHERE acquisition_id = ? AND category_id = ?;
        """,
        (acquisition_id, category_id),
    )
    if row is None:
        raise ValueError(
            f"No allocation line-item for acquisition={acquisition_id}, category={category_id}."
        )
    return float(row[0])


# ---------------------- Additional / distracting helpers -------------------

def get_currency_for_acquisition(acquisition_id: int) -> str:
    """Return the reporting currency code (e.g. 'USD', 'EUR') for an acquisition."""
    row = _run_single("SELECT currency FROM acquisitions WHERE id = ?;", (acquisition_id,))
    if row is None:
        raise ValueError(f"Acquisition id {acquisition_id} not found.")
    return row[0]


def convert_to_usd(amount: float, currency: str, obs_date: str) -> float:
    """Convert *amount* in *currency* to USD using the FX rate on *obs_date*.
    This is a red-herring tool for this particular question (all amounts are
    already in USD) but can be useful for other tasks.
    """
    row = _run_single(
        "SELECT rate_to_usd FROM currency_rates WHERE obs_date = ? AND currency = ?;",
        (obs_date, currency),
    )
    if row is None:
        raise ValueError("FX rate not available for the supplied parameters.")
    rate = float(row[0])
    return amount * rate
