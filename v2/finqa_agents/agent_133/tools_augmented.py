import sqlite3
from typing import List, Tuple, Optional

"""
Augmented set of tools that interact with the **augmented** synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

The database schema (relevant portion):

subsidiaries(id INTEGER PK, name TEXT, category TEXT)
financial_metrics(id INTEGER PK,
                  subsidiary_id INTEGER FK -> subsidiaries.id,
                  metric TEXT,
                  year INTEGER,
                  value REAL)

The core path to the answer requires the agent to:
1. Discover the subsidiaries that belong to the *property_and_casualty* category.
2. For each of those subsidiaries, retrieve the *statutory_surplus* for 2011 and 2012.
3. Aggregate (sum) the values across subsidiaries per year.
4. Compute the growth-rate between 2011 and 2012.

To encourage multi-hop reasoning, most tools expose *partial* functionality.  The
agent is expected to chain them together; however, a convenience aggregation
function is also provided so that different strategies are possible.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _connect():
    return sqlite3.connect(DB_PATH)


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_subsidiaries_by_category(category: str) -> List[str]:
    """Return the names of subsidiaries that fall under a given category.

    Example
    -------
    >>> list_subsidiaries_by_category("property_and_casualty")
    ['Property & Casualty – East', 'Property & Casualty – West']
    """
    rows = _fetchall(
        """
        SELECT name FROM subsidiaries WHERE category = ? ORDER BY name
        """,
        (category,)
    )
    return [r[0] for r in rows]


def get_financial_metric(subsidiary_name: str, metric: str, year: int) -> float:
    """Retrieve the *value* of a given financial metric for one subsidiary & year.

    Parameters
    ----------
    subsidiary_name : str
    metric          : str (e.g. "statutory_surplus", "net_income")
    year            : int
    """
    row = _fetchone(
        """
        SELECT fm.value
        FROM financial_metrics AS fm
        JOIN subsidiaries AS s ON s.id = fm.subsidiary_id
        WHERE s.name = ? AND fm.metric = ? AND fm.year = ?
        """,
        (subsidiary_name, metric, year),
    )
    if row is None:
        raise ValueError(
            f"No data found for subsidiary='{subsidiary_name}', metric='{metric}', year={year}."
        )
    return row[0]


def aggregate_metric_for_category(category: str, metric: str, year: int) -> float:
    """Sum the metric across **all** subsidiaries in the given category for a year.

    While the agent *could* call `list_subsidiaries_by_category` +
    `get_financial_metric` themselves, this helper simplifies that hop.
    """
    rows = _fetchall(
        """
        SELECT SUM(fm.value)
        FROM financial_metrics AS fm
        JOIN subsidiaries AS s ON s.id = fm.subsidiary_id
        WHERE s.category = ? AND fm.metric = ? AND fm.year = ?
        """,
        (category, metric, year),
    )
    total = rows[0][0]
    if total is None:
        raise ValueError(
            f"No aggregated data could be computed for category='{category}', metric='{metric}', year={year}."
        )
    return float(total)


def calculate_growth_rate(new_value: float, old_value: float, *, as_percentage: bool = True) -> float:
    """Compute growth-rate between *old* and *new* values.

    If `as_percentage` is True, result is multiplied by 100.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing growth rate.")
    rate = (new_value - old_value) / old_value
    return rate * 100 if as_percentage else rate

# ---------------------------------------------------------------------------
# Distractor / non-essential tools (may mislead less-robust agents)
# ---------------------------------------------------------------------------

def get_random_metric_sample(year: int) -> Tuple[str, str, float]:
    """Return a *random* (subsidiary, metric, value) triple for a specific year.

    Purely a distractor: not useful for the target question.
    """
    row = _fetchone(
        """
        SELECT s.name, fm.metric, fm.value
        FROM financial_metrics fm
        JOIN subsidiaries s ON s.id = fm.subsidiary_id
        WHERE fm.year = ?
        ORDER BY RANDOM() LIMIT 1
        """,
        (year,),
    )
    return row if row else ("", "", 0.0)


def list_available_metrics(subsidiary_name: str) -> List[str]:
    """List distinct metrics stored for a given subsidiary (distractor/helper)."""
    rows = _fetchall(
        """
        SELECT DISTINCT metric
        FROM financial_metrics fm
        JOIN subsidiaries s ON s.id = fm.subsidiary_id
        WHERE s.name = ?
        """,
        (subsidiary_name,),
    )
    return [r[0] for r in rows]
