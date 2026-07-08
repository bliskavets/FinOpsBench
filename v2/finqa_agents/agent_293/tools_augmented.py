import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

"""
Extended set of helper tools that work on top of the *augmented* synthetic
finance database produced by ``synthetic_db_generator_augmented.py``.

Design philosophy
-----------------
1.  The **raw data** for intangible assets is split across *components* (rows)
    per year.  The agent therefore needs to:
        a. discover which years exist,
        b. fetch every component for the target years,
        c. aggregate the numeric amounts, and finally
        d. compute the average across years.

2.  To encourage multi-hop reasoning, low-level primitives are exposed instead
    of a single one-shot function that returns the final answer.

3.  A handful of *decoy* utilities accessing an irrelevant table
    (``financial_metrics``) are also provided in order to increase the
    solution space and make the environment more challenging for an agent.
"""

# ---------------------------------------------------------------------------
#                Internal helpers (not intended for direct use)              
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).with_name("synthetic_finance.db")

def _get_connection() -> sqlite3.Connection:
    """Return a fresh **read-only** SQLite connection to the finance DB."""
    uri = f"file:{DB_PATH.resolve()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
#                          Intangible-asset tools                            
# ---------------------------------------------------------------------------

def list_years_with_intangible_data() -> List[int]:
    """Return **all** calendar years that have at least one intangible component."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT DISTINCT year FROM intangible_components ORDER BY year;"
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_intangible_components(year: int) -> List[Tuple[str, int]]:
    """Return the (component_name, amount_thousands) tuples for *year*.

    Example
    -------
    >>> get_intangible_components(2012)
    [('indefinite_life', 218883), ('impairment', -17356), ('foreign_currency', 3339)]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT component_name, amount_thousands
            FROM   intangible_components
            WHERE  year = ?;
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [(row[0], row[1]) for row in rows]


def sum_amounts(values: List[Union[int, float]]) -> float:
    """Utility that returns the arithmetic sum of *values* list."""
    return float(sum(values))


def calculate_average(values: List[Union[int, float]]) -> float:
    """Return the arithmetic mean of *values* list (must be non-empty)."""
    if not values:
        raise ValueError("Input list for calculate_average() cannot be empty.")
    return sum(values) / len(values)

# ---------------------------------------------------------------------------
#                      Decoy / supplementary finance tools                   
# ---------------------------------------------------------------------------

def list_financial_metrics(year: int) -> List[str]:
    """Return the names of financial metrics stored for *year* (decoy tool)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT metric_name FROM financial_metrics WHERE year = ?;",
            (year,),
        )
        return [row[0] for row in cur.fetchall()]


def get_financial_metric_value(year: int, metric_name: str) -> Union[float, None]:
    """Return a *single* financial metric value for (year, metric_name) or None.
    This tool is NOT required to answer the primary question and exists solely
    to broaden the action space for an agent.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_value
            FROM   financial_metrics
            WHERE  year = ? AND metric_name = ?;
            """,
            (year, metric_name),
        )
        row = cur.fetchone()
    return row[0] if row else None