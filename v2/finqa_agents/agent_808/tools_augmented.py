"""
Tools (Augmented Edition)
=========================
High-level helper functions that expose **just enough** information from the
augmented `synthetic_finance.db` database for an agent to compute the
percentage gain on Nike’s sale of the *Starter* brand, while adding a variety
of extra, potentially distracting, affordances.

The database schema (see `synthetic_db_generator_augmented.py`) is deliberately
normalized:

    brands → divestitures → transactions → transaction_amounts

Therefore, an agent must chain **multiple** tool calls to navigate from a
brand name to the monetary amounts it needs (``proceeds`` and ``gain``).  No
single tool yields the final answer outright.

Conventions
===========
* All monetary amounts are expressed in **millions of USD** (float).
* Functions raise ``ValueError`` if the requested entity cannot be found.
* Direct SQL access by an agent is *not* allowed; every query must go through
  one of the public functions defined here.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Optional

DB_PATH = "synthetic_finance.db"  # path expected by the test harness

###############################################################################
# Internal helpers (not exported)
###############################################################################


def _query_single_value(query: str, params: tuple) -> Optional[float]:
    """Execute a SQL query expected to return a single column from one row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return row[0]
    finally:
        conn.close()


def _query_all(query: str, params: tuple = ()) -> List[tuple]:
    """Run a query and return *all* rows as a list of tuples."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# Core navigation tools
###############################################################################


def get_brand_id(brand_name: str) -> int:
    """Return the primary-key ID for the given brand name (case-insensitive)."""
    brand_id = _query_single_value(
        "SELECT id FROM brands WHERE lower(name) = lower(?)", (brand_name,)
    )
    if brand_id is None:
        raise ValueError(f"Brand '{brand_name}' not found in database.")
    return int(brand_id)


def get_latest_divestiture_transaction_id(brand_id: int) -> int:
    """Return the *most recent* transaction ID for a given brand’s divestiture.

    If the brand has never been divested an exception is raised.  The notion
    of "latest" is based on the transaction date field.
    """
    tx_id = _query_single_value(
        """
        SELECT d.transaction_id
        FROM divestitures AS d
        JOIN transactions AS t ON t.id = d.transaction_id
        WHERE d.brand_id = ?
        ORDER BY t.date DESC
        LIMIT 1
        """,
        (brand_id,),
    )
    if tx_id is None:
        raise ValueError(f"No divestiture transaction found for brand_id {brand_id}.")
    return int(tx_id)


def get_transaction_amount_in_mn(transaction_id: int, amount_type: str) -> float:
    """Return the numeric amount (in millions USD) of *amount_type* for the
    specified transaction.
    Example: ``get_transaction_amount_in_mn(1, "proceeds")`` → 60.0
    """
    amt = _query_single_value(
        """
        SELECT amount_mn
        FROM transaction_amounts
        WHERE transaction_id = ? AND lower(amount_type) = lower(?)
        """,
        (transaction_id, amount_type),
    )
    if amt is None:
        raise ValueError(
            f"Amount type '{amount_type}' not found for transaction_id {transaction_id}."
        )
    return float(amt)

###############################################################################
# Supplementary / distractor tools (not required for the optimal plan)
###############################################################################


def list_all_brands() -> List[str]:
    """Return a list of *every* brand present in the database (alphabetical)."""
    rows = _query_all("SELECT name FROM brands ORDER BY name ASC")
    return [r[0] for r in rows]


def list_amount_types_for_transaction(transaction_id: int) -> List[str]:
    """Return the set of amount_type strings available for *transaction_id*."""
    rows = _query_all(
        "SELECT DISTINCT amount_type FROM transaction_amounts WHERE transaction_id = ?",
        (transaction_id,),
    )
    return [r[0] for r in rows]


def get_divestiture_buyer(brand_name: str) -> str:
    """Fetch the buyer’s name for a brand divestiture (informational only)."""
    buyer = _query_single_value(
        """
        SELECT d.buyer
        FROM divestitures AS d
        JOIN brands AS b ON b.id = d.brand_id
        WHERE lower(b.name) = lower(?)
        """,
        (brand_name,),
    )
    if buyer is None:
        raise ValueError(f"Buyer not found for brand '{brand_name}'.")
    return str(buyer)


def list_all_transactions_of_type(tx_type: str) -> List[int]:
    """Return IDs of all transactions matching *tx_type* (e.g. "Divestiture")."""
    rows = _query_all(
        "SELECT id FROM transactions WHERE lower(type) = lower(?) ORDER BY date ASC",
        (tx_type,),
    )
    return [int(r[0]) for r in rows]

###############################################################################
# Module export list
###############################################################################

__all__ = [
    # primary, expected-to-be-used tools
    "get_brand_id",
    "get_latest_divestiture_transaction_id",
    "get_transaction_amount_in_mn",
    # supplementary / distractors
    "list_all_brands",
    "list_amount_types_for_transaction",
    "get_divestiture_buyer",
    "list_all_transactions_of_type",
]