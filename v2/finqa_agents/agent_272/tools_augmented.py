import sqlite3
from typing import List, Tuple, Dict, Any

DB_PATH = "synthetic_finance.db"  # default path produced by the augmented generator


# -----------------------------------------------------------------------------
# Internal helper
# -----------------------------------------------------------------------------

def _connect():
    """Open a read-only SQLite connection to the synthetic DB."""
    # NOTE: regular connection is fine for read-only operations in this context.
    return sqlite3.connect(DB_PATH)


# -----------------------------------------------------------------------------
# High-level tools that an agent can invoke
# -----------------------------------------------------------------------------


def list_all_acquisitions() -> List[Dict[str, Any]]:
    """Return basic identifying information for every acquisition in the DB.

    Each element of the list is a dict with keys:
        id, acquiring_company, acquiree_company, announce_date
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, acquiring_company, acquiree_company, announce_date
            FROM acquisitions
            ORDER BY announce_date
            """
        )
        rows = cur.fetchall()
        res = []
        for r in rows:
            res.append(
                {
                    "id": r[0],
                    "acquiring_company": r[1],
                    "acquiree_company": r[2],
                    "announce_date": r[3],
                }
            )
        return res
    finally:
        conn.close()


def get_acquisition_id(acquiring_company: str, acquiree_company: str) -> int:
    """Resolve and return the (internal) acquisition_id for a given deal.

    Parameters
    ----------
    acquiring_company : str
        Name of the acquirer (case-insensitive, trimmed).
    acquiree_company : str
        Name of the target (case-insensitive, trimmed).
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
            FROM acquisitions
            WHERE lower(acquiring_company) = lower(?)
              AND lower(acquiree_company) = lower(?)
            """,
            (acquiring_company.strip(), acquiree_company.strip()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Acquisition not found in the database.")
        return row[0]
    finally:
        conn.close()


def get_total_purchase_allocation(acquisition_id: int) -> int:
    """Return the `total_purchase_allocation` amount (in thousands)."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """SELECT total_purchase_allocation FROM acquisitions WHERE id = ?""",
            (acquisition_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Acquisition id not found when retrieving total purchase allocation.")
        return row[0]
    finally:
        conn.close()


def get_intangible_breakdown(acquisition_id: int) -> List[Tuple[str, int]]:
    """Return a list of (category, amount) tuples for all identifiable intangible sub-categories."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT category, amount
            FROM intangible_breakdown
            WHERE acquisition_id = ?
            """,
            (acquisition_id,),
        )
        return cur.fetchall()
    finally:
        conn.close()


def get_allocation_item_amount(acquisition_id: int, description: str) -> int:
    """Retrieve a specific allocation line item amount for a given acquisition.

    Useful when an agent wants a direct amount for a description such as
    "goodwill" or "cash paid".
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM allocation_items
            WHERE acquisition_id = ? AND lower(description) = lower(?)
            """,
            (acquisition_id, description.strip()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Allocation item not found for given acquisition.")
        return row[0]
    finally:
        conn.close()


# A registry of tools so that external orchestration can discover them
TOOLS = [
    list_all_acquisitions,
    get_acquisition_id,
    get_total_purchase_allocation,
    get_intangible_breakdown,
    get_allocation_item_amount,
]