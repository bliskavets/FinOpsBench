"""tools_augmented.py

Augmented tool-set that an autonomous agent can invoke to reason about the
(acquisition-related) finance database produced by
`synthetic_db_generator_augmented.py`.

Design goals
============
1.  Provide a **multi-hop** path to the correct answer.
    • The agent must first locate the "Biolucent" acquisition, obtain its
      primary key, then pull two distinct monetary figures and finally convert
      them into a percentage.
2.  Expose several *distractor* tools that look plausible but are completely
    irrelevant for solving the task.  This encourages good tool-selection
    skills and penalises superficial reasoning.
3.  Keep each tool self-contained and human-readable so an LLM can understand
    its purpose from the docstring alone.

All monetary figures are stored **in thousands of USD** consistent with the
original disclosure.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

###############################################################################
# Internal helpers – NOT exposed to the agent                                 #
###############################################################################
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Light wrapper around SQLite execution returning *all* result rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Core information-retrieval tools                                            #
###############################################################################

def search_acquisition_by_name(partial_name: str) -> List[Dict[str, str]]:
    """
    Search the `acquisitions` table for rows whose *target_name* contains the
    supplied *partial_name* (case-insensitive).

    Returns a list of dictionaries **sorted alphabetically** by target name.
    Each dictionary has two keys:
        • "id"   – the internal database identifier (integer)
        • "name" – the exact target_name string stored in the DB

    Example
    -------
    >>> search_acquisition_by_name("bio")
    [{'id': 1, 'name': 'Biolucent'}]
    """
    rows = _run_query(
        """
        SELECT id, target_name
        FROM acquisitions
        WHERE LOWER(target_name) LIKE '%' || LOWER(?) || '%'
        ORDER BY target_name ASC;
        """,
        (partial_name,),
    )
    return [{"id": r[0], "name": r[1]} for r in rows]


def get_final_purchase_price(acquisition_id: int) -> float:
    """
    Given an *acquisition_id*, return the `final_purchase_price` (in thousands
    of USD) recorded for that deal.
    """
    rows = _run_query(
        "SELECT final_purchase_price FROM acquisitions WHERE id = ? LIMIT 1;",
        (acquisition_id,),
    )
    if not rows:
        raise ValueError(f"Acquisition id {acquisition_id} not found.")
    return float(rows[0][0])


def get_allocation_for_category(acquisition_id: int, category_name: str) -> float:
    """
    Return the *amount* allocated to a specific purchase-price *category* for a
    particular acquisition.

    Parameters
    ----------
    acquisition_id : int
        Primary key of the acquisition of interest (obtainable via
        `search_acquisition_by_name`).
    category_name : str
        Human-readable category label such as "developed technology and know
        how" or "goodwill" (case-insensitive).
    """
    rows = _run_query(
        """
        SELECT ai.amount
        FROM acquisition_items   AS ai
        JOIN categories          AS c  ON c.id = ai.category_id
        WHERE ai.acquisition_id = ? AND LOWER(c.name) = LOWER(?)
        LIMIT 1;
        """,
        (acquisition_id, category_name),
    )
    if not rows:
        raise ValueError(
            f"Category '{category_name}' not found for acquisition id {acquisition_id}."
        )
    return float(rows[0][0])


def list_categories_for_acquisition(acquisition_id: int) -> List[Dict[str, float]]:
    """
    List *all* category/amount pairs that make up the purchase-price allocation
    schedule for the specified acquisition.

    Returns
    -------
    List of dictionaries with keys: "category" (str) and "amount" (float).
    """
    rows = _run_query(
        """
        SELECT c.name, ai.amount
        FROM acquisition_items AS ai
        JOIN categories        AS c ON c.id = ai.category_id
        WHERE ai.acquisition_id = ?
        ORDER BY c.name;
        """,
        (acquisition_id,),
    )
    return [{"category": r[0], "amount": r[1]} for r in rows]

###############################################################################
# Numerical helper                                                            #
###############################################################################

def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return *part* as a percentage of *whole* (rounded) plus a '%' sign."""
    if whole == 0:
        raise ZeroDivisionError("Argument 'whole' must be non-zero.")
    pct = round(part / whole * 100, decimals)
    return f"{pct}%"

###############################################################################
# Distractor tools (plausible but irrelevant)                                 #
###############################################################################

def get_synergy_npv(acquisition_name: str) -> float:
    """
    Fetch the Net Present Value (NPV) of synergy estimates for *acquisition_name*.
    Warning: This figure is NOT required for computing purchase-price
    allocation percentages.
    """
    rows = _run_query(
        """
        SELECT se.npv
        FROM synergy_estimates AS se
        JOIN acquisitions     AS a ON a.id = se.acquisition_id
        WHERE LOWER(a.target_name) = LOWER(?)
        LIMIT 1;
        """,
        (acquisition_name,),
    )
    if not rows:
        raise ValueError(f"No synergy estimate stored for acquisition '{acquisition_name}'.")
    return float(rows[0][0])


def get_total_earnout_max_payout(acquisition_name: str) -> float:
    """
    Return the *maximum* earn-out payout specified for the given acquisition.
    Irrelevant for answering allocation questions but may entice careless
    agents to chase the wrong path.
    """
    rows = _run_query(
        """
        SELECT es.max_payout
        FROM earnout_schedules AS es
        JOIN acquisitions      AS a  ON a.id = es.acquisition_id
        WHERE LOWER(a.target_name) = LOWER(?)
        LIMIT 1;
        """,
        (acquisition_name,),
    )
    if not rows:
        raise ValueError(f"No earn-out data stored for acquisition '{acquisition_name}'.")
    return float(rows[0][0])