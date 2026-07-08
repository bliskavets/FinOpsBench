"""tools_augmented.py
High-level abstractions that sit on top of the *augmented* SQLite database
created by `synthetic_db_generator_augmented.py`.

The goal is to expose only business-level helper functions – an agent must
compose several of them (multi-hop) to arrive at the final answer.  No raw SQL
interface is revealed.

All helpers talk to the database file `synthetic_finance.db` **in the current
working directory**.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# ────────────────────────────  Internal helpers  ──────────────────────────── #
###############################################################################

def _fetchall(query: str, params: Tuple[Any, ...] | None = None):
    """Execute *query* against the finance DB and return all rows."""
    if params is None:
        params = ()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# ─────────────────────────────  Public tool API  ──────────────────────────── #
###############################################################################

def list_lease_categories() -> List[str]:
    """Return the names of all lease categories present in the database.

    Example result: ["capital", "operating", "short-term", "finance"].
    """
    rows = _fetchall("SELECT name FROM lease_category ORDER BY name")
    return [r[0] for r in rows]


def list_obligations_for_category(category_name: str) -> List[Tuple[str, int]]:
    """Get the undiscounted minimum lease payments for one category.

    Parameters
    ----------
    category_name : str
        Human-readable name of the lease category (e.g. "capital").  Case-
        sensitive – use :func:`list_lease_categories` first if unsure.

    Returns
    -------
    List of (year_bucket, obligation_mil) tuples ordered by *year_bucket*.
    """
    rows = _fetchall(
        """
        SELECT lo.year_bucket, lo.obligation_mil
        FROM lease_obligation lo
        JOIN lease_category  lc ON lc.category_id = lo.category_id
        WHERE lc.name = ?
        ORDER BY lo.year_bucket
        """,
        (category_name,),
    )
    return [(year, int(amt)) for year, amt in rows]


def get_total_obligations_for_category(category_name: str) -> int:
    """Return the *total* undiscounted minimum payments for *category_name*."""
    (total,) = _fetchall(
        """
        SELECT SUM(lo.obligation_mil)
        FROM lease_obligation lo
        JOIN lease_category lc ON lc.category_id = lo.category_id
        WHERE lc.name = ?
        """,
        (category_name,),
    )[0]
    return int(total)


def list_footnote_items_for_category(category_name: str) -> List[str]:
    """Return *distinct* foot-note item identifiers linked to a category.

    If no foot-notes are associated the result is an empty list.
    """
    rows = _fetchall(
        """
        SELECT DISTINCT f.item
        FROM footnote               f
        JOIN obligation_footnote_map m ON m.footnote_id  = f.footnote_id
        JOIN lease_obligation       lo ON lo.obligation_id = m.obligation_id
        JOIN lease_category         lc ON lc.category_id   = lo.category_id
        WHERE lc.name = ?
        ORDER BY f.item
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_footnote_amount(item: str) -> Optional[int]:
    """Return the amount (in millions) associated with *item* or *None*."""
    rows = _fetchall("SELECT amount_mil FROM footnote WHERE item = ?", (item,))
    return None if not rows else int(rows[0][0])

###############################################################################
# ────────────────────────────  Distraction helpers  ───────────────────────── #
###############################################################################

def list_operating_lease_footnotes() -> List[Tuple[str, int]]:
    """Return foot-notes tied to the *operating* lease category (decoy)."""
    items = list_footnote_items_for_category("operating")
    return [(it, get_footnote_amount(it)) for it in items]
