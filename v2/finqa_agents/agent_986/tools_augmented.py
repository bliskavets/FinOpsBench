import sqlite3
from pathlib import Path
from typing import List, Optional

"""
This module exposes a richer (and slightly more confusing) set of tools that
operate on the **augmented** synthetic database produced by
`synthetic_db_generator_augmented.py`.

The goal is to keep the path to the correct answer *reachable* but to force an
agent to take at least two-three reasoning steps, while also offering a couple
of red-herring helpers that are **not** required for the optimal solution.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT visible to the agent)
# ---------------------------------------------------------------------------

def _ensure_db() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found. "
            "Run synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(DB_PATH)


def _lookup_category_id(name_or_alias: str) -> Optional[int]:
    """Return the *id* for either an exact category name or for one of its aliases.
    If the token cannot be resolved, return ``None``.
    """
    token = name_or_alias.strip().lower()
    conn = _ensure_db()
    try:
        cur = conn.cursor()
        # 1. Direct match against primary name
        cur.execute(
            "SELECT id FROM obligation_categories WHERE lower(name)=?;", (token,)
        )
        row = cur.fetchone()
        if row:
            return int(row[0])

        # 2. Maybe it is an alias
        cur.execute(
            "SELECT category_id FROM obligation_category_aliases WHERE lower(alias)=?;",
            (token,),
        )
        row = cur.fetchone()
        if row:
            return int(row[0])
        # not found
        return None
    finally:
        conn.close()


def _fetch_single_val(query: str, params: tuple) -> int:
    conn = _ensure_db()
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows – check parameters.")
        return int(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools below (available to the agent)
# ---------------------------------------------------------------------------

def list_primary_obligation_categories() -> List[str]:
    """Return the names of *primary* obligation categories (noise excluded)."""
    conn = _ensure_db()
    try:
        cur = conn.execute(
            "SELECT name FROM obligation_categories WHERE is_primary=1 ORDER BY id;"
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def resolve_category_alias(alias: str) -> str:
    """Map a potentially ambiguous alias to the canonical primary category name.
    Raises ``ValueError`` if the alias cannot be mapped.
    """
    c_id = _lookup_category_id(alias)
    if c_id is None:
        raise ValueError(f"Alias '{alias}' cannot be resolved to a primary category.")
    query = "SELECT name FROM obligation_categories WHERE id=?;"
    conn = _ensure_db()
    try:
        cur = conn.execute(query, (c_id,))
        return cur.fetchone()[0]
    finally:
        conn.close()


def get_total_for_category(category_name: str) -> int:
    """Return the total amount associated with *category_name*.

    The *category_name* may in fact be an alias; the function resolves it.
    """
    c_id = _lookup_category_id(category_name)
    if c_id is None:
        raise ValueError(f"Unknown category or alias '{category_name}'.")
    query = "SELECT total_amount FROM obligation_category_totals WHERE category_id=?;"
    return _fetch_single_val(query, (c_id,))


def get_grand_contractual_total() -> int:
    """Return the overall total of all contractual obligations (row 'total')."""
    return get_total_for_category("total")


# ---------------------------------------------------------------------------
# Extra – granular but irrelevant helpers (potential distractions).
# ---------------------------------------------------------------------------


def get_bucket_amount(category_name: str, term_bucket: str) -> int:
    """Return the numeric amount for *category_name* in the selected *term_bucket*.

    term_bucket must be one of: '<1y', '1-3y', '4-5y', '>5y'.
    This function is **not** required for the asked question but may entice an
    agent to explore a longer path.
    """
    term_token = term_bucket.strip()
    if term_token not in {"<1y", "1-3y", "4-5y", ">5y"}:
        raise ValueError("Invalid term bucket provided.")
    c_id = _lookup_category_id(category_name)
    if c_id is None:
        raise ValueError(f"Unknown category/alias '{category_name}'.")
    query = (
        "SELECT amount FROM obligation_payments "
        "WHERE category_id=? AND term_bucket=?;"
    )
    return _fetch_single_val(query, (c_id, term_token))

# ---------------------------------------------------------------------------
# Generic math helpers (explicit to make multi-hop reasoning visible).
# ---------------------------------------------------------------------------

def compute_ratio(numerator: int, denominator: int) -> float:
    """Return the raw ratio *numerator / denominator* as a float."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    return numerator / denominator


def ratio_to_percentage(ratio: float, digits: int = 1) -> float:
    """Convert a *ratio* (e.g. 0.447) into a percentage (44.7) rounded."""
    return round(ratio * 100, digits)
