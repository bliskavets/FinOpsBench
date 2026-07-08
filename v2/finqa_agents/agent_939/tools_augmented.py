import sqlite3
from typing import List, Optional

"""
Augmented set of high-level abstractions ("tools") built on top of the
richer star-schema database produced by **synthetic_db_generator_augmented.py**.
The public surface intentionally requires the caller to combine several
atomic utilities (multi-hop reasoning) in order to reach the final
answer.

Only the functions listed in ``__all__`` are exposed to the outside
world.  They are written to be deterministic and side-effect free so
that they can be safely invoked by an automated agent.
"""

###############################################################################
# Internal constants / helpers – NOT EXPOSED AS TOOLS
###############################################################################

_DB_PATH = "synthetic_finance.db"  # default location of the generated DB


def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Run *query* with *params* and return the first row or ``None``."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


###############################################################################
# TOOL DEFINITIONS – These are the API surface available to the agent
###############################################################################

def list_companies() -> List[str]:  # type: ignore
    """Return a lexicographically-sorted list with the names of all companies
    present in the database."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def find_company_id(name: str) -> int:  # type: ignore
    """Return the *company_id* that corresponds to *name*.

    Raises:
        ValueError – if the company is not found.
    """
    row = _fetch_one("SELECT company_id FROM companies WHERE name = ?;", (name,))
    if row is None:
        raise ValueError(f"Company '{name}' not found in database.")
    return int(row[0])


def list_metrics() -> List[str]:  # type: ignore
    """Return all metric names sorted alphabetically."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def find_metric_id(metric_name: str) -> int:  # type: ignore
    """Return the *metric_id* for a given *metric_name* (exact match).

    Raises ``ValueError`` if the metric does not exist.
    """
    row = _fetch_one("SELECT metric_id FROM metrics WHERE name = ?;", (metric_name,))
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return int(row[0])


def get_metric_amount_by_ids(company_id: int, metric_id: int, year: int) -> float:  # type: ignore
    """Retrieve *amount* for the (company, metric, year) triple using their IDs.

    Example::
        >>> cid = find_company_id("Goldman Sachs")
        >>> mid = find_metric_id("pre_tax_earnings")
        >>> get_metric_amount_by_ids(cid, mid, 2011)
        4443.0
    """
    query = (
        """
        SELECT fd.amount
        FROM   financial_data AS fd
        JOIN   years          AS y  USING(year_id)
        WHERE  fd.company_id = ?
          AND  fd.metric_id  = ?
          AND  y.calendar_year = ?;
        """
    )
    row = _fetch_one(query, (company_id, metric_id, year))
    if row is None:
        raise ValueError("Requested metric value not found in the database.")
    return float(row[0])


def compute_growth_rate(previous_year_value: float, current_year_value: float) -> float:  # type: ignore
    """Compute percentage growth from *previous_year_value* → *current_year_value*.

    Formula: ``(current - previous) / previous * 100``.
    A negative result denotes a decline.
    """
    if previous_year_value == 0:
        raise ZeroDivisionError("Previous year value is zero – growth rate undefined.")
    return (current_year_value - previous_year_value) / previous_year_value * 100


def format_percentage(value: float, decimals: int = 1) -> str:  # type: ignore
    """Return *value* formatted as a percentage string with *decimals* decimals."""
    return f"{round(value, decimals):.{decimals}f}%"

###############################################################################
# Additional (distractor) tools – not required for the optimal plan but
# publicly exposed to enlarge the search space for autonomous agents.
###############################################################################


def get_operating_expenses(company_name: str, year: int) -> float:  # type: ignore
    """Return operating expenses for *company_name* and *year* – if available.
    Used purely as a distractor for the current task.
    """
    cid = find_company_id(company_name)
    mid = find_metric_id("operating_expenses")
    return get_metric_amount_by_ids(cid, mid, year)


###############################################################################
# Public export list
###############################################################################

__all__ = [
    # core mapping helpers
    "list_companies",
    "find_company_id",
    "list_metrics",
    "find_metric_id",

    # metric value retrieval
    "get_metric_amount_by_ids",

    # numeric helpers
    "compute_growth_rate",
    "format_percentage",

    # distractors
    "get_operating_expenses",
]