import sqlite3
from functools import lru_cache
from typing import List, Tuple

"""
Augmented Tools Module
----------------------
These helper functions expose a *narrow* interface on top of the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.

The module purposefully splits the access path into several small utilities so
that solving the task requires chaining multiple tool calls (company → metric →
value → arithmetic).  A handful of extra helper tools are included to increase
surface area and potential distraction for an LLM-based agent.
"""

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a cached connection to the SQLite database."""
    # The DB may not exist at import time (e.g., before tests call the generator)
    # so we open lazily when first needed.
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Company-related tools
# ---------------------------------------------------------------------------

def list_available_companies() -> List[str]:
    """Return a lexicographically sorted list of all company names present."""
    cur = _get_connection().cursor()
    cur.execute("SELECT company_name FROM companies ORDER BY company_name ASC;")
    return [row[0] for row in cur.fetchall()]


def get_company_id(company_name: str) -> int:
    """
    Translate a company name into its internal numeric identifier.

    Args:
        company_name: The exact name of the company (case-sensitive).

    Returns:
        int: The corresponding `company_id`.

    Raises:
        ValueError if the company cannot be found.
    """
    cur = _get_connection().cursor()
    cur.execute("SELECT company_id FROM companies WHERE company_name = ?;", (company_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return int(row[0])


# ---------------------------------------------------------------------------
# Metric-related tools
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return a lexicographically sorted list of all liquidity metric names."""
    cur = _get_connection().cursor()
    cur.execute("SELECT metric_name FROM liquidity_metrics ORDER BY metric_name ASC;")
    return [row[0] for row in cur.fetchall()]


def get_metric_id(metric_name: str) -> int:
    """
    Translate a metric name into its internal numeric identifier.

    Args:
        metric_name: The textual name of the metric (case-sensitive).

    Returns:
        int: The corresponding `metric_id`.

    Raises:
        ValueError if the metric cannot be found.
    """
    cur = _get_connection().cursor()
    cur.execute("SELECT metric_id FROM liquidity_metrics WHERE metric_name = ?;", (metric_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return int(row[0])


# ---------------------------------------------------------------------------
# Values & calculations
# ---------------------------------------------------------------------------

def fetch_metric_value(company_id: int, metric_id: int, fiscal_year: int) -> int:
    """
    Fetch a single numeric metric value (expressed in thousands of USD).

    Args:
        company_id: Internal numeric id obtained via `get_company_id`.
        metric_id:  Internal numeric id obtained via `get_metric_id`.
        fiscal_year: Four-digit year.

    Returns:
        int: The stored value.

    Raises:
        ValueError if the (company, metric, year) tuple is absent.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT value
          FROM liquidity_values
         WHERE company_id  = ?
           AND metric_id   = ?
           AND fiscal_year = ?;
        """,
        (company_id, metric_id, fiscal_year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No value stored for company_id={company_id}, metric_id={metric_id}, year={fiscal_year}.")
    return int(row[0])


def compute_difference(newer_value: int, older_value: int) -> int:
    """Return the simple arithmetic difference (newer − older)."""
    return newer_value - older_value


# ---------------------------------------------------------------------------
# Additional (distractor) helpers – *not* required for the correct plan
# ---------------------------------------------------------------------------

def calculate_average_metric(company_id: int, metric_id: int, start_year: int, end_year: int) -> float:
    """
    Calculate the mean of a metric over an inclusive range of years.
    This is *not* needed to answer the core question but may tempt an
    inattentive agent.
    """
    if start_year > end_year:
        start_year, end_year = end_year, start_year  # normalise order

    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT AVG(value)
          FROM liquidity_values
         WHERE company_id = ?
           AND metric_id  = ?
           AND fiscal_year BETWEEN ? AND ?;
        """,
        (company_id, metric_id, start_year, end_year),
    )
    row = cur.fetchone()
    return float(row[0]) if row and row[0] is not None else float('nan')
