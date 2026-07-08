"""tools_augmented.py
A richer set of abstractions built on top of the augmented synthetic_finance.db.
All helper functions hide SQL details from the agent and force it to reason in
multiple hops (e.g. first locate an acquisition → then pull specific numbers →
then compute the final percentage).
"""

import sqlite3
from typing import List, Tuple, Optional

# NOTE: every tool assumes the DB was generated at the default location
DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers — NOT exposed to the agent directly
###############################################################################

def _open_conn():
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Utility wrapper that returns the first row or None."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


###############################################################################
# Public tool functions
###############################################################################

# ---- Discovery helpers ------------------------------------------------------

def list_acquisitions() -> List[str]:
    """Return the names of all acquisitions recorded in the ledger.

    Useful for an agent to discover what targets exist before drilling down.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM acquisitions ORDER BY name")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_acquisition_id(acquisition_name: str) -> int:
    """Translate an acquisition's *name* into its internal numeric ID.

    The match is case-insensitive.  Raises ValueError if the name is unknown.
    """
    row = _fetch_one(
        "SELECT id FROM acquisitions WHERE LOWER(name) = LOWER(?)", (acquisition_name,)
    )
    if row is None:
        raise ValueError(f"Acquisition '{acquisition_name}' not found.")
    return row[0]


# ---- Data retrieval helpers -------------------------------------------------

def get_total_purchase_allocation(acquisition_id: int) -> int:
    """Return the *total purchase allocation* for a given acquisition (in USD)."""
    row = _fetch_one(
        "SELECT total_purchase_allocation FROM acquisitions WHERE id = ?", (acquisition_id,)
    )
    if row is None:
        raise ValueError(f"Acquisition id {acquisition_id} not found.")
    return row[0]


def get_allocation_item_amount(acquisition_id: int, item_name: str) -> int:
    """Return the amount (in USD) of a specific allocation item for the acquisition.

    Item name lookup is case-insensitive.
    """
    row = _fetch_one(
        """
        SELECT amount FROM allocation_items
        WHERE acquisition_id = ? AND LOWER(item_name) = LOWER(?)
        """,
        (acquisition_id, item_name),
    )
    if row is None:
        raise ValueError(
            f"Item '{item_name}' not found for acquisition id {acquisition_id}."
        )
    return row[0]


def list_allocation_items(acquisition_id: int) -> List[Tuple[str, int]]:
    """Return all (item_name, amount) pairs for the given acquisition.

    Mostly a discovery/distractor helper.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT item_name, amount FROM allocation_items WHERE acquisition_id = ?",
            (acquisition_id,),
        )
        return cur.fetchall()
    finally:
        conn.close()


# ---- Generic math helper ----------------------------------------------------

def calculate_percentage(numerator: int, denominator: int) -> str:
    """Return the whole-number percentage of numerator/denominator as a string.

    Example: calculate_percentage(2, 5) -> "40%".
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing percentage.")
    percent = round((numerator / denominator) * 100)
    return f"{percent}%"


# ---- Bonus distractor tools -------------------------------------------------

def get_latest_fx_rate(currency: str) -> float:
    """Return the most recent USD exchange rate for *currency* (e.g. 'EUR').

    Completely irrelevant for the current question but may mislead an
    exploration-heavy agent.
    """
    row = _fetch_one(
        """
        SELECT usd_rate FROM fx_rates
        WHERE UPPER(currency) = UPPER(?)
        ORDER BY as_of DESC LIMIT 1
        """,
        (currency,),
    )
    if row is None:
        raise ValueError(f"Currency '{currency}' does not exist in fx_rates table.")
    return row[0]


def get_recent_headlines(acquisition_name: str, limit: int = 3) -> List[str]:
    """Return *limit* most‐recent news headlines for a given acquisition name.

    Distractor helper; not required to answer the target question.
    """
    acq_id = get_acquisition_id(acquisition_name)
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT headline FROM news_headlines
            WHERE acquisition_id = ?
            ORDER BY published_on DESC, id DESC LIMIT ?
            """,
            (acq_id, limit),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


__all__ = [
    "list_acquisitions",
    "get_acquisition_id",
    "get_total_purchase_allocation",
    "get_allocation_item_amount",
    "list_allocation_items",
    "calculate_percentage",
    "get_latest_fx_rate",  # distractor
    "get_recent_headlines",  # distractor
]