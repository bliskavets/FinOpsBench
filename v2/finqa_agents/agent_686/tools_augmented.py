"""tools_augmented.py

High-level, human-readable helper functions that sit on top of the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.
Each function is intended to be callable by an LLM-based agent via the smol-agents
`ToolCallingAgent` wrapper.

Only abstractions are exposed – there is NO direct SQL execution capability for the
agent.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default location created by the generator

###############################################################################
# Internal helpers (not exposed to the agent)                                 #
###############################################################################

def _get_db_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a SQLite connection with a lightweight row factory."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _fetch_one(query: str, params: Tuple = ()) -> Optional[sqlite3.Row]:
    conn = _get_db_connection()
    try:
        cur = conn.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetch_all(query: str, params: Tuple = ()) -> List[sqlite3.Row]:
    conn = _get_db_connection()
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# Public tools available for the agent                                        #
###############################################################################

# --------------------------------------------------------------------------- #
# Acquisition-level discovery                                                 #
# --------------------------------------------------------------------------- #

def list_all_closed_acquisitions() -> List[Dict]:
    """Return a list of *closed* acquisitions.

    Each element is a dict with keys: `id`, `acquirer`, `target`, `announcement_date`.
    This allows an agent to discover the identifier it will need for subsequent
    line-item queries.
    """
    rows = _fetch_all(
        """
        SELECT id, acquirer, target, announcement_date
        FROM acquisitions
        WHERE deal_status = 'Closed'
        ORDER BY announcement_date;
        """
    )
    return [dict(row) for row in rows]


def get_acquisition_id(acquirer_name: str, target_name: str) -> int:
    """Return the *acquisition id* that matches the given acquirer *and* target.

    The match is case-insensitive and trims surrounding whitespace. If no exact
    match is found, a `ValueError` is raised so that the agent can catch it.
    """
    row = _fetch_one(
        """
        SELECT id
        FROM acquisitions
        WHERE lower(trim(acquirer)) = lower(trim(?))
          AND lower(trim(target)) = lower(trim(?))
          AND deal_status = 'Closed'
        LIMIT 1;
        """,
        (acquirer_name, target_name),
    )
    if row is None:
        raise ValueError("Acquisition not found – check names provided.")
    return int(row["id"])

# --------------------------------------------------------------------------- #
# Line-item interrogation                                                     #
# --------------------------------------------------------------------------- #

def list_allocation_line_items(acquisition_id: int) -> Dict[str, float]:
    """Return *all* allocation line-items for a given acquisition id.

    A dictionary mapping `line_item` ➔ `amount_thousands` is returned.  This can be
    useful for an agent to inspect data before choosing which metrics to use.
    """
    rows = _fetch_all(
        """
        SELECT line_item, amount_thousands
        FROM allocation_line_items
        WHERE acquisition_id = ?;
        """,
        (acquisition_id,),
    )
    return {row["line_item"]: row["amount_thousands"] for row in rows}


def get_line_item_amount(acquisition_id: int, line_item_key: str) -> float:
    """Fetch the numeric amount (in thousands of dollars) for a single line item.

    The search is case-insensitive.
    """
    row = _fetch_one(
        """
        SELECT amount_thousands
        FROM allocation_line_items
        WHERE acquisition_id = ? AND lower(line_item) = lower(?)
        LIMIT 1;
        """,
        (acquisition_id, line_item_key),
    )
    if row is None:
        raise ValueError(
            f"Line item '{line_item_key}' not found for acquisition id {acquisition_id}."
        )
    return float(row["amount_thousands"])


def filter_line_items_by_category(acquisition_id: int, category: str) -> Dict[str, float]:
    """Return all line items for *acquisition_id* that belong to a given *category*.

    Categories are stored in the `line_item_categories` lookup table.  This tool
    can lead an agent down alternative reasoning paths (e.g., aggregating all
    intangible assets) and therefore serves both as utility and a potential
    distraction.
    """
    rows = _fetch_all(
        """
        SELECT ali.line_item, ali.amount_thousands
        FROM allocation_line_items AS ali
        JOIN line_item_categories AS cat USING (line_item)
        WHERE ali.acquisition_id = ? AND lower(cat.category) = lower(?);
        """,
        (acquisition_id, category),
    )
    return {row["line_item"]: row["amount_thousands"] for row in rows}

# --------------------------------------------------------------------------- #
# Generic numeric utility                                                     #
# --------------------------------------------------------------------------- #

def calculate_percentage(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Return *numerator* as a percentage of *denominator*.

    If *round_to_int* is True (default) the percentage is rounded to the nearest
    whole integer and returned as a string with a trailing '%' sign. Otherwise
    the raw float percentage is formatted to two decimal places.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")

    pct_value = (numerator / denominator) * 100.0
    if round_to_int:
        pct_value = round(pct_value)
        return f"{int(pct_value)}%"
    return f"{pct_value:.2f}%"

# --------------------------------------------------------------------------- #
# Noise / decoy helpers (may mislead an inattentive agent)                    #
# --------------------------------------------------------------------------- #

def list_line_item_categories() -> List[str]:
    """Return the distinct set of categories used to tag allocation line items."""
    rows = _fetch_all("SELECT DISTINCT category FROM line_item_categories ORDER BY category;")
    return [row["category"] for row in rows]


def get_random_acquisition_summary() -> Dict:
    """Return a random acquisition (possibly irrelevant) with summary information.

    The summary includes:*id*, *acquirer*, *target*, *total_purchase_allocation_thousands*.
    This tool is intentionally provided to increase the branching factor of the
    agent's reasoning tree – the target data might not be the one it needs.
    """
    row = _fetch_one(
        """
        SELECT id, acquirer, target, total_purchase_allocation_thousands
        FROM acquisitions
        ORDER BY RANDOM()
        LIMIT 1;
        """
    )
    if row is None:
        raise RuntimeError("No acquisitions found in database (unexpected state).")
    return dict(row)  # type: ignore – sqlite row is dict-like
