import sqlite3
import os
from typing import List, Dict

# Path to the synthetic database (created by synthetic_db_generator.py)
DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")


def _get_connection():
    """Return a read-only connection to the SQLite database."""
    # Using URI mode to open read-only. If the DB does not exist yet, normal connection will raise.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# --------------------  TOOLS  --------------------

def find_purchase_ids_by_keyword(keyword: str) -> List[int]:
    """
    Search purchase descriptions for the given keyword (case-insensitive) and
    return a list of matching purchase_id values.

    Parameters
    ----------
    keyword : str
        A word or phrase expected to appear in the `description` column, e.g. "houston".

    Returns
    -------
    List[int]
        List of purchase IDs whose description contains the keyword. The list
        may be empty if no purchase matches.
    """
    keyword_like = f"%{keyword.lower()}%"
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT purchase_id
            FROM purchases
            WHERE LOWER(description) LIKE ?
            """,
            (keyword_like,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def fetch_total_price_mn(purchase_id: int) -> float:
    """
    Get the total purchase price (in millions) for the specified purchase.

    Parameters
    ----------
    purchase_id : int
        The ID retrieved via other tools.

    Returns
    -------
    float
        Total price for the deal, expressed in millions of dollars.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT total_price_mn FROM purchases WHERE purchase_id = ?", (purchase_id,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No purchase with id {purchase_id} found.")
    return float(row[0])


def fetch_allocation_for_category(purchase_id: int, category_keyword: str) -> float:
    """
    Retrieve the allocation amount (in millions) for a given category keyword.
    The match is performed case-insensitively against the `category` column.

    Parameters
    ----------
    purchase_id : int
        The target purchase ID.
    category_keyword : str
        A word or phrase expected to be found in the category name, e.g.
        "in-service real estate".

    Returns
    -------
    float
        The amount allocated to the matching category (in millions).
        Raises ValueError if no matching allocation is found.
    """
    keyword_like = f"%{category_keyword.lower()}%"
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount_mn
            FROM allocations
            WHERE purchase_id = ? AND LOWER(category) LIKE ?
            """,
            (purchase_id, keyword_like),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No allocation found for purchase_id {purchase_id} and keyword '{category_keyword}'."
        )
    return float(row[0])


def list_allocations_for_purchase(purchase_id: int) -> Dict[str, float]:
    """
    Return a mapping of all allocation categories to their respective amounts
    (in millions) for the specified purchase. This is a convenience/helper tool
    that may not be strictly necessary for the optimal plan, but can aid
    exploration.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT category, amount_mn FROM allocations WHERE purchase_id = ?",
            (purchase_id,),
        )
        rows = cur.fetchall()
    return {cat: float(amt) for cat, amt in rows}


# A harmless distractor tool that is *not* required to answer the question

def get_average_allocation_across_deals(category_keyword: str) -> float:
    """
    Return the average allocation (in millions) for all purchases whose
    allocation category matches the keyword. This tool is **not** necessary to
    solve the current question but is provided to increase the search space.
    """
    keyword_like = f"%{category_keyword.lower()}%"
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT AVG(amount_mn)
            FROM allocations
            WHERE LOWER(category) LIKE ?
            """,
            (keyword_like,),
        )
        row = cur.fetchone()
    if row is None or row[0] is None:
        raise ValueError(f"No allocations found matching '{category_keyword}'.")
    return float(row[0])


__all__ = [
    "find_purchase_ids_by_keyword",
    "fetch_total_price_mn",
    "fetch_allocation_for_category",
    "list_allocations_for_purchase",
    "get_average_allocation_across_deals",
]