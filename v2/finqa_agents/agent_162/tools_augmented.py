import sqlite3
from typing import List, Tuple, Dict, Any

"""
A richer toolset that works on top of the **augmented** SQLite schema produced
by `synthetic_db_generator_augmented.py`.

The database is intentionally more complex than the minimal version; therefore
most tools below expose relatively *low-level* access to single tables.  An
agent will usually have to chain several tool calls together (e.g. obtain the
primary-key identifiers first and only then fetch the metric value), which
creates a multi-hop reasoning path.

Only a subset of these utilities is strictly necessary to answer the VaR
comparison question, while the rest act as decoys or provide ancillary data.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper for running a single SQL query and retrieving the first column of the
# first row.  Errors are surfaced as ValueError so that agents get readable
# feedback.
# ---------------------------------------------------------------------------

def _single_value_query(query: str, params: Tuple[Any, ...]) -> Any:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No result found for query: {} with params {}".format(query, params))
    return row[0]

# ---------------------------------------------------------------------------
# TOOLS THAT ARE ACTUALLY USEFUL FOR SOLVING THE TASK
# ---------------------------------------------------------------------------

def get_risk_category_id(category_name: str) -> int:
    """Return the internal primary-key identifier for a given risk category.

    Example:
        >>> get_risk_category_id("interest rates")
        3
    """
    query = "SELECT id FROM risk_categories WHERE LOWER(name) = LOWER(?)"
    return int(_single_value_query(query, (category_name,)))


def get_fiscal_year_id(year: int) -> int:
    """Return the id from the fiscal_years table that corresponds to the given
    calendar year (e.g. 2016)."""
    query = "SELECT id FROM fiscal_years WHERE year = ?"
    return int(_single_value_query(query, (year,)))


def get_var_value(category_id: int, year_id: int, metric_name: str) -> float:
    """Retrieve a VaR (or other) metric value in $ millions.

    Parameters
    ----------
    category_id : int
        Primary-key id from risk_categories table.
    year_id : int
        Primary-key id from fiscal_years table.
    metric_name : str
        Name of the metric (e.g. "avg_daily_var", "high_var", …).
    """
    metric_query = "SELECT id FROM var_metrics WHERE LOWER(metric_name) = LOWER(?)"
    metric_id = _single_value_query(metric_query, (metric_name,))

    value_query = (
        "SELECT value_million "
        "FROM   var_values "
        "WHERE  category_id = ? AND year_id = ? AND metric_id = ?"
    )
    return float(_single_value_query(value_query, (category_id, year_id, metric_id)))

# ---------------------------------------------------------------------------
# EXPLORATORY / DECOY TOOLS
# ---------------------------------------------------------------------------

def list_risk_categories() -> List[str]:
    """Return all distinct risk category names present in the database.
    This may include categories that are irrelevant to the question."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM risk_categories ORDER BY name")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def list_available_metrics() -> List[str]:
    """Return all metric names (including decoys such as 'high_var')."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT metric_name FROM var_metrics ORDER BY metric_name")
    metrics = [r[0] for r in cur.fetchall()]
    conn.close()
    return metrics


def get_exposure(category_id: int, year_id: int) -> float:
    """Return the (irrelevant) average exposure figure for a category-year pair.
    Exists purely to distract the agent; not useful for the VaR question."""
    query = (
        "SELECT avg_exposure FROM exposures "
        "WHERE category_id = ? AND year_id = ?"
    )
    return float(_single_value_query(query, (category_id, year_id)))


def get_all_var_metrics_for_category_year(category_name: str, year: int) -> Dict[str, float]:
    """Return a mapping metric_name → value_million for a category/year pair.
    Contains both the target metric and decoys. Useful for agents that prefer
    to inspect the whole set first and then pick what they need."""
    cid = get_risk_category_id(category_name)
    yid = get_fiscal_year_id(year)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT vm.metric_name, vv.value_million
        FROM   var_values vv
        JOIN   var_metrics vm ON vm.id = vv.metric_id
        WHERE  vv.category_id = ? AND vv.year_id = ?
        """,
        (cid, yid),
    )
    result = {name: val for name, val in cur.fetchall()}
    conn.close()
    return result
