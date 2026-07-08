import sqlite3
from functools import wraps
from typing import List, Optional

"""
This module exposes a richer collection of helper functions ("tools") that an
agent can call to reason over the augmented database created by
`synthetic_db_generator_augmented.py`.

The design philosophy is to split the retrieval path into multiple steps so
that an agent must chain together several tool calls in order to obtain all
numeric inputs required to answer the end-user question.  Additional decoy
helpers are provided to increase the branching factor of possible tool
selections.
"""

_DB_PATH = "synthetic_finance.db"  # default path produced by the DB generator


# ---------------------------------------------------------------------------
# Low-level decorator to manage the SQLite connection life-cycle
# ---------------------------------------------------------------------------

def _with_connection(func):
    """Decorator that opens a short-lived SQLite connection and passes a cursor."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(_DB_PATH)
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            cur = conn.cursor()
            return func(cur, *args, **kwargs)
        finally:
            conn.close()

    return wrapper


# ---------------------------------------------------------------------------
# Core tools that are actually needed for the correct plan
# ---------------------------------------------------------------------------

@_with_connection
def list_available_contract_names(cur) -> List[str]:
    """
    Return the names of all leasing contracts registered in the database.
    """
    cur.execute("SELECT contract_name FROM contracts ORDER BY contract_name;")
    return [row[0] for row in cur.fetchall()]


@_with_connection
def fetch_contract_id_by_name(cur, contract_name: str) -> Optional[int]:
    """
    Translate a human-readable contract name to its internal `contract_id`.
    Returns None if the contract is not found.
    """
    cur.execute(
        """
        SELECT contract_id
        FROM contracts
        WHERE contract_name = ?
        """,
        (contract_name,),
    )
    row = cur.fetchone()
    return row[0] if row else None


@_with_connection
def fetch_lease_payment_amount(cur, contract_id: int, year_label: str) -> Optional[int]:
    """
    Retrieve the minimum lease payment (in thousands of dollars) for the given
    contract and year label (e.g. "2022", "years thereafter").
    Returns None if the row does not exist.
    """
    cur.execute(
        """
        SELECT amount_thousands
        FROM lease_payments_schedule
        WHERE contract_id = ? AND year_label = ?
        """,
        (contract_id, year_label),
    )
    row = cur.fetchone()
    return row[0] if row else None


@_with_connection
def fetch_present_value_for_contract(cur, contract_id: int) -> Optional[int]:
    """
    Return the present value of net minimum lease payments (in thousands of
    dollars) for the specified contract.
    """
    cur.execute(
        """
        SELECT present_value_thousands
        FROM lease_present_values
        WHERE contract_id = ?
        """,
        (contract_id,),
    )
    row = cur.fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Decoy / ancillary tools (not needed for the final answer but may distract)
# ---------------------------------------------------------------------------

@_with_connection
def list_all_lessees(cur) -> List[str]:
    """Return the list of all lessee names stored in the contracts table."""
    cur.execute("SELECT DISTINCT lessee FROM contracts ORDER BY lessee;")
    return [row[0] for row in cur.fetchall()]


@_with_connection
def fetch_total_lease_payments(cur, contract_id: int) -> Optional[int]:
    """
    Fetch the row labeled "total" from the lease_payment_schedule for the given
    contract, if present.
    """
    cur.execute(
        """
        SELECT amount_thousands
        FROM lease_payments_schedule
        WHERE contract_id = ? AND year_label = 'total'
        """,
        (contract_id,),
    )
    row = cur.fetchone()
    return row[0] if row else None


@_with_connection
def fetch_interest_component(cur, contract_id: int, year_label: str) -> Optional[int]:
    """Return the stored interest component for the given contract and year."""
    cur.execute(
        """
        SELECT interest_component_thousands
        FROM interest_components
        WHERE contract_id = ? AND year_label = ?
        """,
        (contract_id, year_label),
    )
    row = cur.fetchone()
    return row[0] if row else None
