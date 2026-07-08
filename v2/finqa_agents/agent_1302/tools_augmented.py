import sqlite3
from typing import Optional, List, Tuple

"""
Augmented toolset that works with the more sophisticated version of the
synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.
All helpers hide the underlying SQL layer from the language-model agent and
expose small, composable building-blocks instead.  Agents are expected to
chain several of these tools in order to derive the final answer.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level INTERNAL helper (not intended for direct use by agents)
# ---------------------------------------------------------------------------

def _fetch_single_numeric(query: str, params: Tuple) -> Optional[float]:
    """Execute a scalar SELECT that returns a single numeric cell."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return float(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tool functions – the surfaces that an agent can call                |
# ---------------------------------------------------------------------------

def list_available_cost_categories() -> List[str]:
    """
    Return a list with names of all cost categories stored in the database.
    Useful for exploration when the agent is not sure about the exact wording
    of a category.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM categories ORDER BY name ASC")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_category_cost_for_year(category_name: str, fiscal_year: int) -> Optional[float]:
    """
    Return the nominal cost amount (synthetic units) for a given
    `category_name` and `fiscal_year` (e.g. 2013).
    """
    query = (
        "SELECT cc.cost_value "
        "FROM category_costs cc "
        "JOIN categories c ON c.id = cc.category_id "
        "WHERE lower(c.name) = lower(?) AND cc.fiscal_year = ?"
    )
    return _fetch_single_numeric(query, (category_name, fiscal_year))


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """
    Compute the percentage change from `old_value` to `new_value`.

    Returned value is expressed as *percentage points* (i.e. "10" means 10 %).
    Formula: 100 * (new - old) / old
    """
    if old_value == 0:
        raise ValueError("Cannot compute percentage change relative to zero.")
    return 100.0 * (new_value - old_value) / old_value


def compute_difference(value_a: float, value_b: float) -> float:
    """Return the arithmetic difference value_a - value_b."""
    return value_a - value_b

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not strictly needed for the answer)      |
# ---------------------------------------------------------------------------

def list_acquisitions_after(year: int) -> List[Tuple[str, int, float]]:
    """
    Return a list of (target_name, acquisition_year, cost_million) for all
    acquisitions that happened strictly after the given `year`.
    Provided as noise – irrelevant to the subscription-cost question.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT target_name, acquisition_year, cost_million "
            "FROM acquisitions WHERE acquisition_year > ? ORDER BY acquisition_year ASC",
            (year,),
        )
        return cur.fetchall()
    finally:
        conn.close()
