import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location of the synthetic DB


def _get_db_connection():
    """Internal helper that opens a read-only connection to the SQLite database."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------
# Primary tools that an agent can call
# ---------------------------------------------------------

def get_purchase_allocation_amount(description: str) -> int:
    """Retrieve the numeric amount (in thousands) for a specific purchase-allocation line item.

    Parameters
    ----------
    description : str
        The exact description text of the desired line item (case-insensitive).

    Returns
    -------
    int
        The amount associated with the line item.  For credit balances the value can be negative.
    """
    conn = _get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM purchase_allocation
            WHERE lower(description) = lower(?)
            """,
            (description.strip(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Line item '{description}' not found in purchase_allocation table.")
        return row[0]
    finally:
        conn.close()


def get_total_purchase_allocation_amount() -> int:
    """Return the overall total purchase allocation amount for the acquisition."""
    return get_purchase_allocation_amount("total purchase allocation")


# ---------------------------------------------------------
# Supplementary discovery tool (may help the agent, but is not strictly required)
# ---------------------------------------------------------

def list_purchase_allocation_items() -> List[Tuple[str, int]]:
    """List all purchase-allocation line items along with their amounts.

    Returns
    -------
    List[Tuple[str, int]]
        A list of (description, amount) pairs for every row in the purchase_allocation table.
    """
    conn = _get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT description, amount FROM purchase_allocation")
        return cur.fetchall()
    finally:
        conn.close()


# A simple registry that the agent implementation can iterate over.
TOOLS = [
    get_purchase_allocation_amount,
    get_total_purchase_allocation_amount,
    list_purchase_allocation_items,
]
