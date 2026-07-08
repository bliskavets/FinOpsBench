"""tools_augmented.py
---------------------------------
High-level, human-friendly accessors that sit on top of the *augmented* synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

Every function in this file is intended to be callable by a language-model
agent via the smol-agents Tool interface.  Therefore the surface area is kept
small, the behaviour is deterministic and no raw SQL knowledge is required on
part of the agent.

All numeric amounts are expressed in **millions of U.S. dollars** – exactly as
stored in the source table – and returned as Python `float` values.  Callers
can format / round them as required.
"""
from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Module-level constant pointing at the augmented DB (created beforehand).
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helper utilities (NOT exposed as tools)                            #
###############################################################################

def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Execute the query and return a single row or ``None`` if empty."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tool functions                                                       #
###############################################################################

def list_obligation_types(only_in_total: bool = False) -> List[str]:
    """Return the names of contractual-obligation categories.

    Parameters
    ----------
    only_in_total : bool, default False
        • When *False* (default)  → return **all** obligation names (including
          those flagged as informational).
        • When *True*            → return only the obligations that are marked
          *include_in_total = 1* in `obligations_meta`.

    Example
    -------
    >>> list_obligation_types(True)
    ['long-term debt', 'fixed rate interest', 'operating leases',
     'purchase obligations']
    """
    if only_in_total:
        rows = _fetch_all(
            "SELECT name FROM obligations_meta WHERE include_in_total = 1 ORDER BY name"
        )
    else:
        rows = _fetch_all("SELECT name FROM obligations_meta ORDER BY name")
    return [r[0] for r in rows]


def get_obligation_id_by_name(name: str) -> int:
    """Return the *item_id* associated with the provided obligation *name*.

    The search is performed case-insensitively.  Raises ``ValueError`` when no
    matching row is found.
    """
    row = _fetch_one(
        "SELECT item_id FROM obligations_meta WHERE LOWER(name) = LOWER(?)", (name,)
    )
    if row is None:
        raise ValueError(f"No obligation named '{name}' found in the database")
    return int(row[0])


def get_obligation_amount_by_id(item_id: int) -> float:
    """Return the *aggregate* dollar amount (in millions) for the given *item_id*."""
    row = _fetch_one(
        "SELECT amount FROM obligation_amounts WHERE item_id = ?", (item_id,)
    )
    if row is None or row[0] is None:
        raise ValueError(f"No aggregate amount recorded for obligation id {item_id}")
    return float(row[0])


def get_bucketed_breakdown(name: str) -> Dict[str, float]:
    """Return a dict mapping time-bucket → amount for the specified obligation.

    Useful for agents that wish to inspect the maturity profile; *not necessary*
    to answer the main question, thus acting as a potential distraction.
    """
    item_id = get_obligation_id_by_name(name)
    rows = _fetch_all(
        "SELECT bucket, amount FROM obligation_time_buckets WHERE item_id = ?",
        (item_id,),
    )
    return {bucket: float(amount) for bucket, amount in rows}


def compute_total_of_included_obligations() -> float:
    """Dynamically compute the grand total as the sum of *included* obligations.

    This function intentionally *ignores* the dedicated "total" summary row and
    aggregates only those obligations flagged `include_in_total = 1`.  Agents
    may call this to cross-check that the published summary figure is correct.
    """
    row = _fetch_one(
        """
        SELECT SUM(a.amount)
          FROM obligation_amounts a
          JOIN obligations_meta m ON m.item_id = a.item_id
         WHERE m.include_in_total = 1
        """
    )
    # SUM() always returns a single row even if no matches (value will be None)
    if row is None or row[0] is None:
        raise RuntimeError("Failed to compute aggregate total across obligations")
    return float(row[0])


def get_published_grand_total() -> float:
    """Return the amount stored in the dedicated "total" summary row."""
    item_id = get_obligation_id_by_name("total")
    return get_obligation_amount_by_id(item_id)

###############################################################################
# Additional *distractor* tools                                               #
# (They do not help answer the main question but look tempting to an agent.)  #
###############################################################################

def list_all_transactions(limit: int = 5) -> List[Tuple]:
    """Return up to *limit* random transaction rows from the `transactions` table.

    The information is unrelated to contractual obligations but may lure an
    unwary agent down a rabbit hole.
    """
    rows = _fetch_all(
        "SELECT id, txn_date, description, amount FROM transactions LIMIT ?", (limit,)
    )
    return rows


def get_company_overview() -> Dict[str, str]:
    """Return a trivial overview of the single dummy company in the database."""
    row = _fetch_one("SELECT ticker, name FROM companies LIMIT 1")
    if row is None:
        return {}
    ticker, name = row
    return {"ticker": ticker, "name": name}
