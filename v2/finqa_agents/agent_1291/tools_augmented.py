import os
import sqlite3
from typing import List, Tuple

"""
Augmented tools for interacting with the richer synthetic_finance.db created by
synthetic_db_generator_augmented.py.  All helper functions that hit the
underlying SQLite database are wrapped by user-facing tool functions so that an
LLM agent cannot send arbitrary SQL.

The design purposefully forces the agent to make *multiple* hops:
1. Resolve a textual name to an internal numeric id.
2. Discover which calendar years exist for that id.
3. Fetch the cumulative value for a particular year.

Extra tools for benchmarks are exposed as possible red-herrings.
"""

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper — NEVER expose directly to the agent
# ---------------------------------------------------------------------------

def _ro_connection():
    """Return a *read-only* SQLite connection using URI mode."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# TOOLS – visible to the agent
# ---------------------------------------------------------------------------

def find_company_id(company_name: str) -> int:
    """Resolve a company name to its internal numeric id.

    Parameters
    ----------
    company_name : str
        Exact (case-insensitive) company name, e.g. "jpmorgan chase".

    Returns
    -------
    int
        Integer primary-key id of the company.
    """
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM companies WHERE LOWER(company_name)=LOWER(?)", (company_name,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return row[0]


def list_years_for_company(company_id: int) -> List[int]:
    """Return all calendar years for which cumulative-return data exist for a company.

    Parameters
    ----------
    company_id : int
        Primary-key id obtained via `find_company_id`.

    Returns
    -------
    List[int]
        Sorted list of available years (e.g. [2013, 2014, ...]).
    """
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year
        FROM cumulative_returns
        WHERE entity_type='company' AND entity_id=?
        ORDER BY year
        """,
        (company_id,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_cumulative_value_for_company(company_id: int, year: int) -> float:
    """Fetch the cumulative-return dollar value for a given company & year.

    Example
    -------
    >>> cid = find_company_id("jpmorgan chase")
    >>> get_cumulative_value_for_company(cid, 2018)
    189.57
    """
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cumulative_value
        FROM cumulative_returns
        WHERE entity_type='company' AND entity_id=? AND year=?
        """,
        (company_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No cumulative value for company_id={company_id} in {year}.")
    return row[0]

# ---------------------------------------------------------------------------
# Additional (distractor) tools for benchmarks
# ---------------------------------------------------------------------------

def find_benchmark_id(benchmark_name: str) -> int:
    """Resolve a benchmark name to its numeric id (potential distraction)."""
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM benchmarks WHERE LOWER(benchmark_name)=LOWER(?)",
        (benchmark_name,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Benchmark '{benchmark_name}' not found.")
    return row[0]


def list_years_for_benchmark(benchmark_id: int) -> List[int]:
    """List available years for a given benchmark id (mostly noise)."""
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year FROM cumulative_returns
        WHERE entity_type='benchmark' AND entity_id=?
        ORDER BY year
        """,
        (benchmark_id,),
    )
    years = [r[0] for r in cur.fetchall()]
    conn.close()
    return years


def get_cumulative_value_for_benchmark(benchmark_id: int, year: int) -> float:
    """Retrieve cumulative value for a benchmark in a given year."""
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cumulative_value FROM cumulative_returns
        WHERE entity_type='benchmark' AND entity_id=? AND year=?
        """,
        (benchmark_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No value found for that benchmark & year.")
    return row[0]
