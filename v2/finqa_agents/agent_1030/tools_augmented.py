import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Any

"""
A richer toolset that works with the augmented synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.  The tools purposefully include both
useful and potentially‐distracting helpers.  Nothing gives the final answer
outright: an agent will need several hops (at minimum: discover the correct
lease –> obtain the earliest payment & total –> compute the percentage).
"""

_DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools) ------------------------------------
# ---------------------------------------------------------------------------

def _ro_conn() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _fetchone(query: str, params: Tuple[Any, ...] = ()) -> Optional[Any]:
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None


def _fetchall(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple[Any, ...]]:
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows


# ---------------------------------------------------------------------------
# Public tool functions ------------------------------------------------------
# ---------------------------------------------------------------------------

# 1 ───────────────────────────────────────────────────────────────────────────

def list_available_leases() -> List[str]:
    """Return the names of all leases stored in the database."""
    rows = _fetchall("SELECT lease_name FROM leases ORDER BY lease_id")
    return [r[0] for r in rows]


# 2 ───────────────────────────────────────────────────────────────────────────

def get_lease_id_by_name(lease_name: str) -> int:
    """Return the numeric ID for a lease given its name.  Raises ValueError if
    the lease cannot be found.
    """
    lease_id = _fetchone("SELECT lease_id FROM leases WHERE lease_name = ?", (lease_name,))
    if lease_id is None:
        raise ValueError(f"Lease named '{lease_name}' not found.")
    return int(lease_id)


# 3 ───────────────────────────────────────────────────────────────────────────

def list_payment_year_labels_for_lease(lease_id: int) -> List[str]:
    """Return the set of payment_year_label values for the given lease, sorted in
    a logical order (numeric years ascending, then other labels)."""
    # Fetch numeric year labels and sort as ints; keep non-numeric labels after.
    rows = _fetchall(
        "SELECT payment_year_label FROM lease_payment_schedule WHERE lease_id = ?",
        (lease_id,),
    )
    labels = [r[0] for r in rows]
    numeric = sorted([x for x in labels if x.isdigit()], key=int)
    non_numeric = [x for x in labels if not x.isdigit()]
    return numeric + non_numeric


# 4 ───────────────────────────────────────────────────────────────────────────

def get_payment_amount_for_year(lease_id: int, year_label: str) -> int:
    """Return the amount (in thousands) scheduled for the given year label for
    the specified lease.  The year_label can be a 4-digit year or a text such
    as 'years thereafter' or 'total'.  Raises ValueError if not present."""
    amt = _fetchone(
        """
        SELECT amount_thousands
        FROM lease_payment_schedule
        WHERE lease_id = ? AND payment_year_label = ?
        """,
        (lease_id, year_label),
    )
    if amt is None:
        raise ValueError("No payment row matches the given parameters.")
    return int(amt)


# 5 ───────────────────────────────────────────────────────────────────────────

def get_earliest_numeric_payment_year_for_lease(lease_id: int) -> int:
    """Return the earliest (minimum) numeric payment year for the given lease."""
    year = _fetchone(
        """
        SELECT MIN(CAST(payment_year_label AS INTEGER))
        FROM lease_payment_schedule
        WHERE lease_id = ? AND payment_year_label GLOB '[0-9][0-9][0-9][0-9]'
        """,
        (lease_id,),
    )
    if year is None:
        raise ValueError("Lease contains no numeric year rows.")
    return int(year)


# 6 ───────────────────────────────────────────────────────────────────────────

def get_total_future_payments_for_lease(lease_id: int) -> int:
    """Return the 'total' future minimum lease payments amount for the lease."""
    return get_payment_amount_for_year(lease_id, "total")


# 7 ───────────────────────────────────────────────────────────────────────────
# The following helpers may distract an agent; they are NOT necessary but could
# plausibly entice.
# ---------------------------------------------------------------------------

def get_consolidated_total_future_payments() -> int:
    """Return the grand total of future minimum lease payments across *all*
    leases (this is a red-herring for the target question)."""
    amt = _fetchone(
        """
        SELECT SUM(amount_thousands)
        FROM lease_payment_schedule
        WHERE payment_year_label = 'total'
        """
    )
    return int(amt or 0)


def get_implicit_rate_for_lease(lease_id: int) -> float:
    """Return the implicit lease rate (APR %) for a given lease."""
    rate = _fetchone("SELECT implicit_rate FROM leases WHERE lease_id = ?", (lease_id,))
    if rate is None:
        raise ValueError("Implicit rate not found for lease.")
    return float(rate)
