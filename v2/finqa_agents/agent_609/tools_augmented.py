import sqlite3
from pathlib import Path
from typing import List, Dict, Any

"""
Augmented Tooling Layer
=======================
This module exposes **higher-level helper functions** that sit on top of the
richer v2 database produced by *synthetic_db_generator_augmented.py*.

Design Goals
------------
1.  Break the retrieval / computation chain into **multiple hops** so that an
    agent must orchestrate several tool calls to reach the final answer.
    Concretely, the recommended path to solve the benchmark question is:

        a)   metric_id = get_metric_id_by_name("Effective Tax Rate")
        b)   rate_2016 = get_metric_value(year=2016, metric_id=metric_id, basis_code="GAAP")
        c)   rate_2015 = get_metric_value(year=2015, metric_id=metric_id, basis_code="GAAP")
        d)   diff       = compute_difference(rate_2016, rate_2015, decimals=1)
        e)   answer     = format_as_percentage(diff)

    Each bullet requires its own tool invocation.

2.  Provide **distractor tools** and optional parameters so that the action
    space is less obvious for an LLM.
"""

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal utility ­– NOT EXPOSED to the agent
# ---------------------------------------------------------------------------

def _ensure_db():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found. Run synthetic_db_generator_augmented.py first."
        )


def _fetchone(sql: str, params: tuple = ()) -> Any:
    _ensure_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in DB for parameters: " + str(params))
        return row[0]


def _fetchall(sql: str, params: tuple = ()) -> List[tuple]:
    _ensure_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Exposed tools (public API)
# ---------------------------------------------------------------------------

def list_all_metrics() -> List[str]:
    """Return a list with the *names* of every metric defined in the database."""
    rows = _fetchall("SELECT metric_name FROM metric_definitions ORDER BY metric_name;")
    return [r[0] for r in rows]


def get_metric_id_by_name(metric_name: str) -> int:
    """Retrieve the internal *metric_id* corresponding to *metric_name*.

    Example
    -------
    >>> get_metric_id_by_name("Effective Tax Rate")
    1
    """
    return int(_fetchone("SELECT metric_id FROM metric_definitions WHERE metric_name = ?;", (metric_name,)))


def list_reporting_bases() -> List[str]:
    """Return the short codes of all reporting bases (e.g., "GAAP", "AS_ADJ")."""
    rows = _fetchall("SELECT basis_code FROM reporting_basis ORDER BY basis_code;")
    return [r[0] for r in rows]


def get_metric_value(year: int, metric_id: int, basis_code: str = "GAAP") -> float:
    """Fetch the *value* for a specific (year, metric, basis) triple.

    Parameters
    ----------
    year : int
        Fiscal year of interest.
    metric_id : int
        Primary-key as obtained via `get_metric_id_by_name`.
    basis_code : str, default "GAAP"
        Reporting basis.

    Returns
    -------
    float
        Numeric value stored in the DB.
    """
    sql = (
        """
        SELECT value
        FROM   metric_values
        WHERE  year = ? AND metric_id = ? AND basis_code = ?;
        """
    )
    return float(_fetchone(sql, (year, metric_id, basis_code)))


def compute_difference(new_value: float, old_value: float, decimals: int = 2) -> float:
    """Return *new_value − old_value* rounded to the requested number of decimals."""
    return round(new_value - old_value, decimals)


def format_as_percentage(value: float, decimals: int = 1) -> str:
    """Format a floating-point *value* as a percentage string with *decimals* precision.

    Example
    -------
    >>> format_as_percentage(1.732, decimals=1)
    '1.7%'
    """
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(round(value, decimals))

# ---------------------------------------------------------------------------
# Distractor / supplementary utilities (not needed for the shortest correct path)
# ---------------------------------------------------------------------------

def fetch_yearly_summary(year: int, basis_code: str = "GAAP") -> Dict[str, float]:
    """Return *all* metrics for a given year and basis as a dict {metric_name: value}.

    This is a **convenience** wrapper that may tempt an agent to pull more data
    than necessary, thus increasing search complexity.
    """
    sql = (
        """
        SELECT md.metric_name, mv.value
        FROM   metric_values AS mv
        JOIN   metric_definitions AS md USING(metric_id)
        WHERE  mv.year = ? AND mv.basis_code = ?;
        """
    )
    rows = _fetchall(sql, (year, basis_code))
    return {name: val for name, val in rows}


def get_random_metric_sample(k: int = 3) -> List[str]:
    """Return *k* random metric names – purely a distraction."""
    sql = "SELECT metric_name FROM metric_definitions ORDER BY RANDOM() LIMIT ?;"
    rows = _fetchall(sql, (k,))
    return [r[0] for r in rows]
