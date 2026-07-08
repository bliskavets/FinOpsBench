import sqlite3
from typing import List, Tuple, Optional

"""
Augmented Tools Library
======================
This module exposes *higher-level* helper functions that sit on top of the
augmented synthetic finance database created via *synthetic_db_generator_
augmented.py*.

The goal of the toolbox is **not** to give direct SQL or table access but to
provide narrowly scoped utilities that an autonomous agent can chain together
in order to answer questions about the underlying data set.

Design principles
-----------------
1.  Each function performs exactly **one** meaningful step so that multi-hop
    reasoning is required to arrive at the final solution.
2.  Any potentially useful piece of information is split out as an individual
    callable (e.g. resolving a business alias into a canonical category-id,
    retrieving a particular metric, calculating a percentage, …).
3.  Superfluous utilities are also present to increase the search space and
    make the environment less trivial for the agent.
"""

# ---------------------------------------------------------------------------
# Database connection helper – kept *private* to this module
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default location used by the generator

def _query_db(query: str, params: Tuple = ()) -> List[sqlite3.Row]:
    """Run a *read-only* SQL query and return the fetched rows."""
    with sqlite3.connect(_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# 1️⃣  Category / Alias resolution utilities
# ---------------------------------------------------------------------------

def get_category_id_by_alias(alias: str) -> Optional[int]:
    """Return the *category_id* that corresponds to the given business *alias*.

    Examples
    --------
    >>> get_category_id_by_alias("smart")
    1
    """
    rows = _query_db(
        """
        SELECT category_id FROM aliases WHERE LOWER(alias) = LOWER(?)
        """,
        (alias.strip(),),
    )
    if not rows:
        return None
    return rows[0]["category_id"]

def get_category_name(category_id: int) -> Optional[str]:
    """Return the *official* category_name for a given id (or *None*)."""
    rows = _query_db(
        "SELECT category_name FROM categories WHERE category_id = ?",
        (category_id,),
    )
    if not rows:
        return None
    return rows[0]["category_name"]

# ---------------------------------------------------------------------------
# 2️⃣  Membership metrics retrieval utilities
# ---------------------------------------------------------------------------

def list_membership_records(category_id: int, year: Optional[int] = None, segment: str = "commercial_medical") -> List[Tuple[str, int, int]]:
    """Return *all* (membership_type, year, members) tuples for a category.

    Parameters
    ----------
    category_id : int
        The canonical identifier for the product segment.
    year : int | None, default = None
        If provided, restrict the results to that particular fiscal year.
    segment : str, default = "commercial_medical"
        Business segment filter (kept for completeness – most questions will
        target the `commercial_medical` numbers).
    """
    query = (
        """
        SELECT membership_type, year, members
        FROM membership_stats
        WHERE category_id = ? AND segment = ?
        """
        + (" AND year = ?" if year is not None else "")
        + " ORDER BY year, membership_type"
    )
    params: Tuple = (category_id, segment) if year is None else (category_id, segment, year)
    rows = _query_db(query, params)
    return [(r["membership_type"], r["year"], r["members"]) for r in rows]

def get_membership_value(category_id: int, membership_type: str, year: int, segment: str = "commercial_medical") -> Optional[int]:
    """Return the *members* count for a specific key – or *None* if absent."""
    rows = _query_db(
        """
        SELECT members FROM membership_stats
        WHERE category_id = ? AND membership_type = ? AND year = ? AND segment = ?
        """,
        (category_id, membership_type.lower(), year, segment),
    )
    return rows[0]["members"] if rows else None

# ---------------------------------------------------------------------------
# 3️⃣  Numeric helpers
# ---------------------------------------------------------------------------

def calculate_percentage(part: int, whole: int, decimals: int = 2) -> float:
    """Compute `part / whole * 100`, rounded to *decimals* places."""
    if whole == 0:
        raise ValueError("'whole' argument must be non-zero when computing a percentage.")
    return round((part / whole) * 100, decimals)

# ---------------------------------------------------------------------------
# 4️⃣  Additional *distractor* utilities (increase search space)
# ---------------------------------------------------------------------------

def list_all_category_aliases() -> List[Tuple[int, str]]:
    """Return *all* (category_id, alias) pairs stored in the DB."""
    rows = _query_db("SELECT category_id, alias FROM aliases ORDER BY category_id, alias")
    return [(r["category_id"], r["alias"]) for r in rows]

def get_category_group(category_id: int) -> Optional[str]:
    """Return the broader `category_group` the category belongs to (or *None*)."""
    rows = _query_db("SELECT category_group FROM categories WHERE category_id = ?", (category_id,))
    return rows[0]["category_group"] if rows else None
