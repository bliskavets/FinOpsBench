import sqlite3
from typing import List, Optional

"""
Augmented Tools Module
----------------------
This module exposes *high-level* helper functions ("tools") that an agent can
invoke when reasoning over the augmented synthetic finance database created by
`synthetic_db_generator_augmented.py`.

All monetary amounts are expressed in **billions of U.S. dollars** exactly as
stored in the DB.

Nothing in this file allows direct SQL to be executed by the agent – each tool
encapsulates a narrowly-scoped query so that the agent must compose several
calls to obtain the final answer.
"""

DB_PATH = "synthetic_finance.db"  # Default location – may be overridden in tests

# ---------------------------------------------------------------------------
# Internal helpers (NOT available to the agent directly)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Return the first column of the first row for the supplied SQL query."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public tools – these are the only functions an agent can call.
# ---------------------------------------------------------------------------

def list_all_pool_names() -> List[str]:
    """Return the **names** of every loan pool tracked in the database.

    Useful as a first exploration step when the agent does not know the exact
    wording of the pool it needs.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM pools ORDER BY name;")
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]


def find_pools_by_keyword(keyword: str) -> List[str]:
    """Return pool names that *case-insensitively* contain the given keyword.

    This utility can help the agent zero-in on a relevant pool when only a part
    of the name (e.g., "Prime") is known.
    """
    pattern = f"%{keyword.lower()}%"
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM pools WHERE LOWER(name) LIKE ? ORDER BY name;", (pattern,))
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]


def get_allowance_billion_for_pool(pool_name: str) -> float:
    """Return the *allowance for loan losses* (in billions) for the specified pool.

    Raises if the pool or its allowance information is missing.
    """
    q = (
        "SELECT af.allowance_billion "
        "FROM allowance_financials af "
        "JOIN pools p ON p.pool_id = af.pool_id "
        "WHERE p.name = ?;"
    )
    value = _fetch_one(q, (pool_name,))
    if value is None:
        raise ValueError(f"Allowance not found for pool '{pool_name}'.")
    return float(value)


def get_carrying_amount_billion_for_pool(pool_name: str) -> float:
    """Return the *net aggregate carrying amount* (in billions) for the pool."""
    q = (
        "SELECT cf.carrying_billion "
        "FROM carrying_financials cf "
        "JOIN pools p ON p.pool_id = cf.pool_id "
        "WHERE p.name = ?;"
    )
    value = _fetch_one(q, (pool_name,))
    if value is None:
        raise ValueError(f"Carrying amount not found for pool '{pool_name}'.")
    return float(value)


def get_misc_metric_for_pool(pool_name: str, metric_name: str) -> Optional[float]:
    """Return an *unrelated* metric value for the given pool if it exists.

    This tool is intentionally included as a potential distraction. The metric
    has **no bearing** on the ratio that the current question ultimately
    requires, but an uninformed agent may choose to inspect it.
    """
    q = (
        "SELECT opm.metric_value "
        "FROM other_pool_metrics opm "
        "JOIN pools p ON p.pool_id = opm.pool_id "
        "WHERE p.name = ? AND opm.metric_name = ?;"
    )
    value = _fetch_one(q, (pool_name, metric_name))
    return None if value is None else float(value)


def get_pools_in_category(category: str) -> List[str]:
    """Return names of pools that belong to a specified *category* (e.g., 'mortgage')."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM pools WHERE category = ? ORDER BY name;", (category,))
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]

# NOTE: We deliberately do *not* provide a one-shot helper that computes the
# ratio; the agent must combine at least two numerical values it acquires from
# separate calls and then perform the arithmetic itself.
