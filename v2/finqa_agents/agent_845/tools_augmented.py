"""tools_augmented.py

A richer, higher-level interface over the augmented synthetic finance database
produced by ``synthetic_db_generator_augmented.py``.

The surface presented here is intentionally broader than what is strictly
necessary for the target task so that an agent must decide which tools are
relevant.  None of the individual tools returns the final answer outright; an
agent needs to chain at least two calls (retrieve individual amounts and then
perform the arithmetic itself).
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Tuple, Union

DB_PATH = "synthetic_finance.db"

###############################################################################
# Low-level helpers (not exposed as tools)                                    #
###############################################################################

def _connect() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def _fetch_line_item_id(conn: sqlite3.Connection, item_name: str) -> int:
    cur = conn.execute(
        "SELECT id FROM line_items WHERE item_name = ?;", (item_name,)
    )
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Line-item '{item_name}' not found in database.")
    return row[0]

###############################################################################
# Public tool functions                                                       #
###############################################################################


def list_items_by_category(category: str) -> List[str]:
    """Return the *names* of all line items that belong to a given category.

    Parameters
    ----------
    category : str
        Example: "net_revenue_variance", "expense", "gross_revenue", …

    Returns
    -------
    list[str]
        Alphabetically sorted list of item names in that category.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT item_name FROM line_items WHERE category = ? ORDER BY item_name;",
            (category,),
        )
        return [row[0] for row in cur.fetchall()]


def get_amount_for_item_period(item_name: str, period: str) -> float:
    """Fetch the numeric amount for *item_name* in the specified *period*.

    Parameters
    ----------
    item_name : str
        The exact textual name of the line item, e.g. "volume/weather".
    period : str
        The comparison period key, e.g. "2011_vs_2010".

    Returns
    -------
    float
        The amount stored in the database.  Raises ``KeyError`` if the item or
        period is unknown.
    """
    with _connect() as conn:
        line_item_id = _fetch_line_item_id(conn, item_name)
        cur = conn.execute(
            """
            SELECT amount
              FROM item_amounts
             WHERE line_item_id = ?
               AND period = ?;
            """,
            (line_item_id, period),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(
                f"Amount for line-item '{item_name}' in period '{period}' not found."
            )
        return row[0]


def fetch_category_amounts(period: str, category: str) -> Dict[str, float]:
    """Return all (item_name -> amount) pairs for a *category* within *period*.

    This can be used to obtain multiple related variances in a single call.
    """
    with _connect() as conn:
        # First, gather IDs and names for the requested category
        cur = conn.execute(
            "SELECT id, item_name FROM line_items WHERE category = ?;", (category,)
        )
        id_name_pairs: List[Tuple[int, str]] = cur.fetchall()
        if not id_name_pairs:
            raise KeyError(f"No items found for category '{category}'.")

        # Now, retrieve the amounts
        results: Dict[str, float] = {}
        for line_id, name in id_name_pairs:
            cur_amt = conn.execute(
                "SELECT amount FROM item_amounts WHERE line_item_id = ? AND period = ?;",
                (line_id, period),
            ).fetchone()
            if cur_amt is not None:
                results[name] = cur_amt[0]
        return results


# ---------------------------------------------------------------------------
# Distraction / supplementary tools                                           
# ---------------------------------------------------------------------------


def top_positive_variances(period: str, category: str, top_n: int = 3) -> List[Tuple[str, float]]:
    """Return the *top_n* positive items within the chosen category & period.

    This is **not** needed for the core task but can mislead a careless agent.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT li.item_name, ia.amount
              FROM item_amounts AS ia
              JOIN line_items AS li ON ia.line_item_id = li.id
             WHERE ia.period = ? AND li.category = ? AND ia.amount > 0
          ORDER BY ia.amount DESC
             LIMIT ?;
            """,
            (period, category, top_n),
        )
        return cur.fetchall()


def total_amount_for_category(period: str, category: str) -> float:
    """Aggregate sum of all amounts within *category* & *period* (noise tool)."""
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT SUM(ia.amount)
              FROM item_amounts AS ia
              JOIN line_items  AS li ON ia.line_item_id = li.id
             WHERE ia.period = ? AND li.category = ?;
            """,
            (period, category),
        )
        row = cur.fetchone()
        return row[0] if row and row[0] is not None else 0.0


__all__ = [
    "list_items_by_category",
    "get_amount_for_item_period",
    "fetch_category_amounts",
    "top_positive_variances",
    "total_amount_for_category",
]
