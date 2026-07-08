"""tools_augmented.py – set of helper tools built on top of the *augmented* synthetic_finance.db.
These tools expose only high-level abstractions – there is **no raw SQL access**.

The surface deliberately contains extra (distracting) helpers so that an agent
needs to reason which utilities are actually helpful for the current task.
"""

import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"  # default location created by the generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: tuple = ()) -> List[tuple]:
    """Execute a read-only query against the SQLite DB and return rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools – imported by the agent / correct_plan.
# ---------------------------------------------------------------------------

# 1) Entity discovery helpers ------------------------------------------------

def list_all_entities() -> List[str]:
    """Return the *names* of every company or index stored in the metadata table."""
    rows = _run_query("SELECT name FROM company_metadata ORDER BY name;")
    return [r[0] for r in rows]

def find_company_ids_by_keyword(keyword: str) -> List[int]:
    """Look up company/index ids whose *name* contains `keyword` (case-insensitive).

    Example:
        find_company_ids_by_keyword("e*trade") → [7]
    """
    rows = _run_query(
        """
        SELECT id FROM company_metadata
        WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'
        ORDER BY id;
        """,
        (keyword,),
    )
    return [r[0] for r in rows]

def get_company_name(company_id: int) -> str:
    """Return the canonical stored name for a company/index given its id."""
    rows = _run_query("SELECT name FROM company_metadata WHERE id = ?;", (company_id,))
    if not rows:
        raise ValueError(f"No company found with id {company_id}")
    return rows[0][0]

# 2) Date dimension helpers --------------------------------------------------

def list_all_date_codes() -> List[str]:
    """Return all available date codes in ascending order (e.g. '12/07')."""
    rows = _run_query("SELECT date_code FROM date_dimension ORDER BY year, month;")
    return [r[0] for r in rows]

def get_date_id(date_code: str) -> int:
    """Return the internal id for a given date_code."""
    rows = _run_query("SELECT id FROM date_dimension WHERE date_code = ?;", (date_code,))
    if not rows:
        raise ValueError(f"Unknown date_code '{date_code}'")
    return int(rows[0][0])

# 3) Fact table access -------------------------------------------------------

def get_cumulative_return(company_id: int, date_id: int) -> float:
    """Return the cumulative total return for (company_id, date_id).

    Raises if the fact is missing.  Rounds to two decimals for convenience.
    """
    rows = _run_query(
        """
        SELECT cumulative_return
        FROM performance_returns_facts
        WHERE company_id = ? AND date_id = ?
        LIMIT 1;
        """,
        (company_id, date_id),
    )
    if not rows:
        raise ValueError(
            f"No cumulative return for company_id={company_id} at date_id={date_id}"
        )
    return round(float(rows[0][0]), 2)

# 4) Simple arithmetic utilities -------------------------------------------

def compute_absolute_difference(a: float, b: float, decimals: int = 2) -> float:
    """Return |a - b| rounded to `decimals`."""
    return round(abs(a - b), decimals)

# 5) Distractor / supplementary tools ---------------------------------------

def get_index_components(index_name_keyword: str) -> List[str]:
    """Return names of companies that are stored as components of the given index.
    Primarily added as a *distractor* – NOT needed for the current task.
    """
    # locate index ids first
    idx_ids = _run_query(
        """
        SELECT id FROM company_metadata
        WHERE category='index' AND LOWER(name) LIKE '%' || LOWER(?) || '%';
        """,
        (index_name_keyword,),
    )
    if not idx_ids:
        return []
    idx_id = idx_ids[0][0]

    rows = _run_query(
        """
        SELECT cm.name
        FROM index_composition ic
        JOIN company_metadata cm ON cm.id = ic.component_company_id
        WHERE ic.index_id = ?
        ORDER BY cm.name;
        """,
        (idx_id,),
    )
    return [r[0] for r in rows]


def get_random_financial_headline(keyword: str) -> str:
    """Return the title of a random news article that roughly matches `keyword`.
    Another distractor – irrelevant for computing performance returns.
    """
    rows = _run_query(
        """
        SELECT title FROM news_articles
        WHERE LOWER(title) LIKE '%' || LOWER(?) || '%'
        ORDER BY RANDOM()
        LIMIT 1;
        """,
        (keyword,),
    )
    return rows[0][0] if rows else "No headline found."