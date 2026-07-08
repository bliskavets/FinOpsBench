import sqlite3
import os
from typing import List, Dict, Tuple, Optional

"""
Augmented tools exposing *selected*, higher-level accessors on top of the
`synthetic_finance.db` that is produced by `synthetic_db_generator_augmented.py`.

The design purposefully splits the end-to-end retrieval path into multiple
smaller hops so that an LLM agent has to chain several tool calls together in
order to reach the information required to answer the benchmark question
(percentage allocation to in-service real estate assets for the Houston deal).

!!  IMPORTANT CONVENTIONS  !!
 • Monetary numbers are expressed in *millions* of USD unless otherwise noted.
 • All look-ups that accept a *keyword* are case-insensitive and use the SQL
   "LIKE" operator wrapped with `%%` wild-cards so partial matches are allowed.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")


def _get_ro_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection opened in URI mode."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#   TOOLS  ───────────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

# 1️⃣  Location-centric helpers ------------------------------------------------

def find_location_ids_by_city(city_keyword: str) -> List[int]:
    """Return *location_id* values whose `city` contains the given keyword."""
    kw = f"%{city_keyword.lower()}%"
    with _get_ro_connection() as conn:
        rows = conn.execute(
            """
            SELECT location_id
            FROM locations
            WHERE LOWER(city) LIKE ?
            """,
            (kw,),
        ).fetchall()
    return [r[0] for r in rows]


def list_purchase_ids_by_location(location_id: int) -> List[int]:
    """List *purchase_id* values that reference the supplied `location_id`."""
    with _get_ro_connection() as conn:
        rows = conn.execute(
            "SELECT purchase_id FROM purchases WHERE location_id = ?;",
            (location_id,),
        ).fetchall()
    return [r[0] for r in rows]


# 2️⃣  Purchase-level helpers ---------------------------------------------------

def search_purchase_ids_by_description(keyword: str) -> List[int]:
    """Scan `description` column of *purchases* for the keyword and return ids."""
    kw = f"%{keyword.lower()}%"
    with _get_ro_connection() as conn:
        rows = conn.execute(
            """
            SELECT purchase_id
            FROM purchases
            WHERE LOWER(description) LIKE ?
            """,
            (kw,),
        ).fetchall()
    return [r[0] for r in rows]


def get_purchase_total_price_mn(purchase_id: int) -> float:
    """Total purchase price (in millions) for the specified deal."""
    with _get_ro_connection() as conn:
        row = conn.execute(
            "SELECT total_price_mn FROM purchases WHERE purchase_id = ?;",
            (purchase_id,),
        ).fetchone()
    if row is None:
        raise ValueError(f"Purchase id {purchase_id} not found.")
    return float(row[0])


# 3️⃣  Category helpers --------------------------------------------------------

def find_category_ids_by_keyword(keyword: str) -> List[int]:
    """Return category_id(s) whose *category_name* contains the given keyword."""
    kw = f"%{keyword.lower()}%"
    with _get_ro_connection() as conn:
        rows = conn.execute(
            """
            SELECT category_id
            FROM categories
            WHERE LOWER(category_name) LIKE ?
            """,
            (kw,),
        ).fetchall()
    return [r[0] for r in rows]


def get_allocation_for_purchase_and_category(purchase_id: int, category_id: int) -> float:
    """Allocation amount (in millions) for `purchase_id` & `category_id`."""
    with _get_ro_connection() as conn:
        row = conn.execute(
            """
            SELECT amount_mn
            FROM purchase_allocations
            WHERE purchase_id = ? AND category_id = ?
            """,
            (purchase_id, category_id),
        ).fetchone()
    if row is None:
        raise ValueError(
            f"No allocation found for purchase {purchase_id} & category {category_id}."
        )
    return float(row[0])


def list_allocations_for_purchase(purchase_id: int) -> List[Tuple[str, float]]:
    """Return all (category_name, amount) pairs for the purchase."""
    with _get_ro_connection() as conn:
        rows = conn.execute(
            """
            SELECT c.category_name, pa.amount_mn
            FROM purchase_allocations pa
            JOIN categories c USING(category_id)
            WHERE pa.purchase_id = ?
            """,
            (purchase_id,),
        ).fetchall()
    return [(r[0], float(r[1])) for r in rows]


# 4️⃣  Distractor / high-level analytical helpers -----------------------------

def average_allocation_across_all_purchases(category_keyword: str) -> Optional[float]:
    """Average allocation (in millions) per matching category across *all* deals."""
    kw = f"%{category_keyword.lower()}%"
    with _get_ro_connection() as conn:
        row = conn.execute(
            """
            SELECT AVG(amount_mn)
            FROM purchase_allocations pa
            JOIN categories c USING(category_id)
            WHERE LOWER(c.category_name) LIKE ?
            """,
            (kw,),
        ).fetchone()
    return None if row is None else (None if row[0] is None else float(row[0]))


def sum_allocations_by_group(purchase_id: int, category_group: str) -> float:
    """Return the *sum* of allocations whose categories belong to the group."""
    with _get_ro_connection() as conn:
        row = conn.execute(
            """
            SELECT SUM(amount_mn)
            FROM purchase_allocations pa
            JOIN categories c USING(category_id)
            WHERE pa.purchase_id = ? AND LOWER(c.category_group) = LOWER(?)
            """,
            (purchase_id, category_group),
        ).fetchone()
    return 0.0 if row is None or row[0] is None else float(row[0])


__all__ = [
    # Location-centric
    "find_location_ids_by_city",
    "list_purchase_ids_by_location",
    # Purchase-level
    "search_purchase_ids_by_description",
    "get_purchase_total_price_mn",
    # Category
    "find_category_ids_by_keyword",
    "get_allocation_for_purchase_and_category",
    "list_allocations_for_purchase",
    # Distractor / aggregate
    "average_allocation_across_all_purchases",
    "sum_allocations_by_group",
]
