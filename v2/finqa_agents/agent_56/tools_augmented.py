import sqlite3
from typing import List, Tuple, Dict, Any

"""
tools_augmented.py
------------------
A richer set of abstractions on top of the **augmented** SQLite
instance produced by `synthetic_db_generator_augmented.py`.

The idea is to expose only granular, composable operations so the agent
must compose several tool calls (multi-hop reasoning) to reach the
final answer.  A handful of irrelevant / distracting utilities are also
provided.
"""

DB_PATH = "synthetic_finance.db"  # Default location – the harness will place the DB here

# ---------------------------------------------------------------------------
# Internal DB helpers                                                        #
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Run an arbitrary SELECT and return *all* rows as Python tuples."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _run_query_single(query: str, params: Tuple[Any, ...] = ()) -> Any:
    """Return the first column of the first row for a scalar query."""
    rows = _run_query(query, params)
    if not rows:
        raise ValueError("No data returned for query: %s | %s" % (query, params))
    return rows[0][0]

# ---------------------------------------------------------------------------
# Domain-focused tools (needed for the gold plan)                            #
# ---------------------------------------------------------------------------

def list_subcategories_for_category(category: str) -> List[str]:
    """
    Return every sub-category that exists for the supplied *category*
    (e.g., for category="noninterest" the DB may contain subcategories
    "total", "trading", etc.).
    """
    rows = _run_query(
        "SELECT subcategory FROM income_categories WHERE category = ? ORDER BY subcategory;",
        (category,),
    )
    return [r[0] for r in rows]


def get_income_category_id(category: str, subcategory: str) -> int:
    """
    Resolve the *surrogate key* (category_id) for a given category /
    subcategory pair.  Raises ValueError if the pair does not exist.
    """
    cid = _run_query_single(
        "SELECT category_id FROM income_categories WHERE category = ? AND subcategory = ?;",
        (category, subcategory),
    )
    return int(cid)


def get_income_amount(category_id: int, fiscal_year: int) -> int:
    """
    Retrieve the amount (in millions) that corresponds to the provided
    category identifier and fiscal year.
    """
    amt = _run_query_single(
        "SELECT amount_millions FROM income_values WHERE category_id = ? AND fiscal_year = ?;",
        (category_id, fiscal_year),
    )
    return int(amt)


def sum_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of a list of integers."""
    return sum(numbers)

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (not required for the answer)               #
# ---------------------------------------------------------------------------

def list_risk_metrics() -> List[str]:
    """Return all metric names available in the risk_metrics table."""
    rows = _run_query("SELECT DISTINCT metric_name FROM risk_metrics ORDER BY metric_name;")
    return [r[0] for r in rows]


def get_risk_metric_value(metric_name: str, fiscal_year: int) -> float:
    """Fetch a specific risk metric figure (purely a distractor)."""
    val = _run_query_single(
        "SELECT value FROM risk_metrics WHERE metric_name = ? AND fiscal_year = ?;",
        (metric_name, fiscal_year),
    )
    return float(val)
