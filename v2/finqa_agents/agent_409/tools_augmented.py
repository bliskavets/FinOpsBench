"""tools_augmented.py
---------------------------------
Augmented toolset that operates on the richer relational schema created by
`synthetic_db_generator_augmented.py`.  All data access is funneled through
small utility functions so that an agent must chain together multiple calls
in order to derive the final answer.
"""

from typing import List, Dict
import sqlite3

DB_PATH = "synthetic_finance.db"  # Same default name used by the generator

# ---------------------------------------------------------------------------
# Low-level helpers (PRIVATE – not to be called by the agent directly)
# ---------------------------------------------------------------------------

def _run_query_one(query: str, params: tuple):
    """Run a SELECT that is expected to return a single row / single column."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows: %s | params=%s" % (query, params))
        return row[0]
    finally:
        conn.close()


def _run_query_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _get_category_id(category_name: str) -> int:
    """Translate a human-readable category name into its internal numeric id."""
    return int(
        _run_query_one("SELECT id FROM categories WHERE name = ?;", (category_name,))
    )

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (intended for the agent)
# ---------------------------------------------------------------------------

def list_all_categories() -> List[str]:
    """Return a list with the names of all available investment categories."""
    rows = _run_query_all("SELECT name FROM categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def search_categories_by_keyword(keyword: str) -> List[str]:
    """Return category names that contain the provided keyword (case-insensitive)."""
    pattern = f"%{keyword.lower()}%"
    rows = _run_query_all(
        "SELECT name FROM categories WHERE LOWER(name) LIKE ? ORDER BY name ASC;",
        (pattern,),
    )
    return [r[0] for r in rows]


def get_category_metadata(category: str) -> Dict[str, str]:
    """Retrieve descriptive meta-information for a given category (noise helper)."""
    row = _run_query_all(
        "SELECT product_group, risk_profile, region FROM categories WHERE name = ?;",
        (category,),
    )
    if not row:
        raise ValueError(f"Unknown category '{category}'.")
    rec = row[0]
    return {
        "product_group": rec[0],
        "risk_profile": rec[1],
        "region": rec[2],
    }


def get_available_years_for_category(category: str) -> List[int]:
    """Return the list of calendar years for which metric data exists."""
    cid = _get_category_id(category)
    rows = _run_query_all(
        "SELECT DISTINCT year FROM metrics WHERE category_id = ? ORDER BY year ASC;",
        (cid,),
    )
    return [int(r[0]) for r in rows]


def list_metric_types(category: str, year: int) -> List[str]:
    """List all metric types stored for the given (category, year) pair."""
    cid = _get_category_id(category)
    rows = _run_query_all(
        "SELECT metric_type FROM metrics WHERE category_id = ? AND year = ? ORDER BY metric_type ASC;",
        (cid, year),
    )
    return [r[0] for r in rows]


def get_metric_value(category: str, year: int, metric_type: str) -> int:
    """Fetch the numeric value (in millions USD) for a specific metric."""
    cid = _get_category_id(category)
    value = _run_query_one(
        "SELECT value FROM metrics WHERE category_id = ? AND year = ? AND metric_type = ?;",
        (cid, year, metric_type),
    )
    return int(value)

# ---------------------------------------------------------------------------
# Convenience composition helpers (these *could* be skipped by an agent.
# They are provided mainly to diversify the available toolset.)
# ---------------------------------------------------------------------------

def sum_metric_values(category: str, year: int, metric_types: List[str]) -> int:
    """Return the arithmetic sum of several metric values (could be negative)."""
    total = 0
    for m in metric_types:
        total += get_metric_value(category, year, m)
    return total
