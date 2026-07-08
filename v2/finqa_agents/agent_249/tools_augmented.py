"""tools_augmented.py
--------------------------------------------------
High-level helper functions ("tools") that an agent can
call while reasoning about the synthetic financial
domain.  These helpers wrap all database access and
thereby hide SQL details from the agent.

The augmented schema has several tables; only a subset is
required to solve the target question, yet many more are
present to increase the search space.  The tools below are
therefore a mix of:
  * Core tools – actually needed to compute the answer.
  * Distractor tools – plausible but irrelevant for the
    target question (increase the chance of a wrong turn).
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a fresh SQLite connection to the synthetic DB (read-only)."""
    # `check_same_thread=False` makes the connection usable from any thread
    return sqlite3.connect(DB_PATH, check_same_thread=False)


# ---------------------------------------------------------------------------
# Core tools (needed to arrive at the correct answer)
# ---------------------------------------------------------------------------

def list_property_categories() -> List[Dict[str, Any]]:
    """Return all property categories that exist in the database.

    Each element is a dict with keys: `id`, `name`.
    The IDs are stable within a single DB generation run and
    can be used with other tools that expect a `category_id`.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name FROM property_category ORDER BY name ASC;")
        rows = cur.fetchall()
    return [{"id": rid, "name": name} for rid, name in rows]


def get_property_category_id(category_name: str) -> int | None:
    """Translate *category_name* to its numeric primary key.

    Returns the integer ID or *None* if no match is found.
    Matching is case-insensitive.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM property_category
            WHERE LOWER(name) = LOWER(?)
            LIMIT 1;
            """,
            (category_name,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def count_properties_by_category_id(category_id: int) -> int:
    """Return how many *asset* rows belong to the given *category_id*."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM property_asset WHERE category_id = ?;",
            (category_id,),
        )
        (cnt,) = cur.fetchone()
    return int(cnt)


def sum_integers(values: List[int]) -> int:
    """Return the arithmetic sum of a list of integers."""
    return sum(int(v) for v in values)


# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not required for the answer)
# ---------------------------------------------------------------------------

def get_financial_summary(category_name: str, fiscal_year: int) -> Dict[str, Any]:
    """Retrieve NOI for *category_name* in *fiscal_year*.

    Returns a dict with `category_name`, `fiscal_year`, `noi`.
    This information is **not** needed to answer the current
    question but may look tempting to the agent.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT pc.name, pfs.fiscal_year, pfs.noi
            FROM property_financial_summary AS pfs
            JOIN property_category AS pc ON pc.id = pfs.category_id
            WHERE LOWER(pc.name) = LOWER(?) AND pfs.fiscal_year = ?
            LIMIT 1;
            """,
            (category_name, fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        return {}
    name, fy, noi = row
    return {"category_name": name, "fiscal_year": fy, "noi": noi}


def list_tenants_with_rating(rating: str) -> List[str]:
    """Return names of tenants that have the specified *credit rating*.

    Purely a distractor; tenants are irrelevant for the target
    property-count question.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM tenant WHERE credit_rating = ? ORDER BY name ASC;",
            (rating,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


__all__ = [
    # Core tools
    "list_property_categories",
    "get_property_category_id",
    "count_properties_by_category_id",
    "sum_integers",
    # Supplementary (distractor) tools
    "get_financial_summary",
    "list_tenants_with_rating",
]
