import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_amount_by_item_keyword(keyword: str) -> Optional[float]:
    """Internal helper that queries the amount where the item text contains the given keyword.
    Returns the first match (there should be only one for well-formed data)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM unrecognized_tax_benefits_2007
            WHERE LOWER(item) LIKE '%' || LOWER(?) || '%'
            LIMIT 1
            """,
            (keyword,),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def get_beginning_balance_2007() -> float:
    """Return the beginning balance (January 1, 2007) of unrecognized tax benefits in millions."""
    amount = _fetch_amount_by_item_keyword("balance january 1 2007")
    if amount is None:
        raise ValueError("Beginning balance not found in database.")
    return amount


def get_ending_balance_2007() -> float:
    """Return the ending balance (December 31, 2007) of unrecognized tax benefits in millions."""
    amount = _fetch_amount_by_item_keyword("balance december 31 2007")
    if amount is None:
        raise ValueError("Ending balance not found in database.")
    return amount


def list_unrecognized_tax_reconciliation_items() -> List[Tuple[str, float]]:
    """Return a list of all reconciliation line items for unrecognized tax benefits in 2007.
    Each element is a tuple of (item description, amount in millions)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT item, amount_millions
            FROM unrecognized_tax_benefits_2007
            ORDER BY id
            """
        )
        return cur.fetchall()
    finally:
        conn.close()

__all__ = [
    "get_beginning_balance_2007",
    "get_ending_balance_2007",
    "list_unrecognized_tax_reconciliation_items",
]