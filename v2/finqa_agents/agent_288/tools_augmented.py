"""tools_augmented.py
=================================================
High-level, safe wrappers that allow an agent to
inspect and query the augmented synthetic database
(`synthetic_finance.db`) **without** giving it raw
SQL access.  The surface intentionally exposes a
rich but noisy API so that correct solutions require
multi-hop reasoning and careful tool selection.
"""

import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

#########################
# Internal helpers (not exposed)
#########################

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: Tuple = ()) -> Tuple:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

#########################
# Public tool functions
#########################

def list_categories() -> List[str]:
    """Return the names of every high-level financial category present in the database."""
    rows = _fetch_all("SELECT category_name FROM categories ORDER BY category_name ASC;")
    return [r[0] for r in rows]


def list_items_in_category(category_name: str) -> List[str]:
    """Return canonical item names that belong to the given category (case-insensitive match)."""
    row = _fetch_one(
        "SELECT id FROM categories WHERE LOWER(category_name)=LOWER(?);", (category_name,)
    )
    if row is None:
        raise ValueError(f"Category '{category_name}' not found.")
    cat_id = row[0]
    items = _fetch_all(
        "SELECT item_name FROM financial_items WHERE category_id=? ORDER BY item_name ASC;",
        (cat_id,),
    )
    return [i[0] for i in items]


def search_financial_item(keyword: str) -> List[str]:
    """Return item names whose canonical name OR any alias includes the keyword (case-insensitive)."""
    pattern = f"%{keyword.lower()}%"
    # 1. Directly in canonical names
    canon_rows = _fetch_all(
        "SELECT item_name FROM financial_items WHERE LOWER(item_name) LIKE ?;", (pattern,)
    )
    canon = {r[0] for r in canon_rows}

    # 2. Via aliases
    alias_rows = _fetch_all(
        """
        SELECT fi.item_name
        FROM item_aliases ia
        JOIN financial_items fi ON fi.id = ia.item_id
        WHERE LOWER(ia.alias) LIKE ?;
        """,
        (pattern,),
    )
    canon.update(r[0] for r in alias_rows)
    return sorted(canon)


def get_item_amount(item_name: str) -> float:
    """Given a *canonical* item name (exact match), return its amount in millions."""
    row = _fetch_one(
        "SELECT amount_millions FROM financial_items WHERE item_name = ?;", (item_name,)
    )
    if row is None:
        raise ValueError(f"Item '{item_name}' not found in database.")
    return float(row[0])


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return a formatted percentage string e.g. "6.2%" with the desired decimal precision."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero.")
    pct = round(numerator / denominator * 100.0, decimals)
    # if decimals>0 maintain trailing zero, else int
    if decimals > 0:
        return f"{pct:.{decimals}f}%"
    return f"{int(pct)}%"

#########################
# Extra (distractor) utilities
#########################

def sum_category_amount(category_name: str) -> float:
    """Return total amount of all items in a category (useful but **not** needed for the target task)."""
    items = list_items_in_category(category_name)
    total = sum(get_item_amount(i) for i in items)
    return total
