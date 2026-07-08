import sqlite3
from functools import lru_cache
from typing import List, Tuple, Optional, Dict

"""
A richer *toolkit* that operates on the **augmented synthetic_finance.db**
created by *synthetic_db_generator_augmented.py*.

The design goals are:
1. Provide several granular tools so that an agent must compose them in
   multiple steps (multi-hop) to reach the answer.
2. Add a handful of "side-quest" tools that look useful but are not strictly
   necessary, increasing the search space for the agent.
"""

###########################################################################
# Internal helpers (not exposed to the agent)                             #
###########################################################################

DB_PATH = "synthetic_finance.db"

@lru_cache(maxsize=1)
def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _query(sql: str, params: Tuple = ()) -> List[sqlite3.Row]:
    cur = _get_conn().execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    return rows

###########################################################################
# Core tools that *can* be used in the optimal plan                       #
###########################################################################

def search_company(keyword: str) -> List[Tuple[int, str]]:
    """Return (company_id, name) pairs whose *name* contains ``keyword``.

    Search is case-insensitive and performs a substring match.
    """
    sql = """
        SELECT company_id, name
        FROM companies
        WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'
    """
    rows = _query(sql, (keyword,))
    return [(r["company_id"], r["name"]) for r in rows]


def search_metric(keyword: str) -> List[Tuple[int, str]]:
    """Return (metric_id, metric_name) pairs whose *metric_name* contains ``keyword``."""
    sql = """
        SELECT metric_id, metric_name
        FROM metrics
        WHERE LOWER(metric_name) LIKE '%' || LOWER(?) || '%'
    """
    rows = _query(sql, (keyword,))
    return [(r["metric_id"], r["metric_name"]) for r in rows]


def get_statement_id(company_id: int, statement_type: str, year: int) -> Optional[int]:
    """Fetch *statement_id* for a given company, type and year.

    Returns ``None`` if no matching statement exists.
    """
    sql = """
        SELECT statement_id
        FROM statements
        WHERE company_id = ? AND statement_type = ? AND year = ?
    """
    rows = _query(sql, (company_id, statement_type, year))
    return rows[0]["statement_id"] if rows else None


def get_line_item_value(statement_id: int, metric_id: int) -> Optional[float]:
    """Return the *value_mm* for *metric_id* inside the specified statement.
    If no such line item exists, ``None`` is returned.
    """
    sql = """
        SELECT value_mm
        FROM statement_line_items
        WHERE statement_id = ? AND metric_id = ?
    """
    rows = _query(sql, (statement_id, metric_id))
    return rows[0]["value_mm"] if rows else None


def calculate_percentage_change(new_value: float, old_value: float, rounded: bool = True) -> float:
    """Compute percentage change from ``old_value`` to ``new_value``.

    If *rounded* is ``True`` (default) the result is rounded to the nearest
    whole number using Python's built-in ``round`` (banker rounding).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    pct = (new_value - old_value) / old_value * 100
    return round(pct) if rounded else pct

###########################################################################
# Extra / distractor tools (not needed for the optimal path)               #
###########################################################################

def list_statement_types(company_id: int) -> List[str]:
    """List all unique *statement_type* values available for the company."""
    sql = """
        SELECT DISTINCT statement_type
        FROM statements
        WHERE company_id = ?
    """
    rows = _query(sql, (company_id,))
    return [r["statement_type"] for r in rows]


def get_metric_values_across_years(company_id: int, metric_keyword: str) -> Dict[int, float]:
    """Return a dictionary of *year → value* for a metric matched by ``metric_keyword``.

    This helper collapses several hops into one and thus *might* look
    convenient to an agent, but it will blindly return the *first* metric that
    matches the keyword (alphabetically) which may lead to incorrect answers
    if the agent is not careful.
    """
    metric_matches = search_metric(metric_keyword)
    if not metric_matches:
        return {}
    metric_id, _ = sorted(metric_matches, key=lambda x: x[1])[0]

    sql = """
        SELECT s.year AS year, li.value_mm AS val
        FROM statements s
        JOIN statement_line_items li ON li.statement_id = s.statement_id
        WHERE s.company_id = ? AND li.metric_id = ?
    """
    rows = _query(sql, (company_id, metric_id))
    return {r["year"]: r["val"] for r in rows}


def get_random_company_names(limit: int = 3) -> List[str]:
    """Return *limit* random company names. Pure distraction."""
    sql = "SELECT name FROM companies ORDER BY RANDOM() LIMIT ?"
    rows = _query(sql, (limit,))
    return [r["name"] for r in rows]
