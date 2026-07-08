import sqlite3
from functools import lru_cache
from typing import List, Tuple, Optional

"""
This module exposes a richer toolset for the augmented synthetic finance
SQLite database built by `synthetic_db_generator_augmented.py`.

The DB schema is intentionally multi-table.  Consequently, most low–level tools
operate on *IDs* (year_id, metric_id) which must first be obtained with helper
functions.  This forces multi-hop reasoning for an agent that wants to fetch a
simple numeric fact.

Only a subset of the tools is strictly needed to answer the target question:
    "In 2010 what was the percent of the new cases as part of the total?"
They are:
    1. get_year_id
    2. get_metric_id
    3. get_asbestos_value_by_ids
Higher-level convenience wrappers (`get_asbestos_new_cases_filed`,
`get_asbestos_total_cases`) are provided as optional shortcuts.

Several *decoy* tools return extraneous information to increase the search
space and make the environment more challenging.
"""

# ---------------------------------------------------------------------------
# Internal DB access helpers
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"

@lru_cache(maxsize=1)
def _get_conn():
    """Return a cached read-only connection to the SQLite database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Core helper tools (IDs)
# ---------------------------------------------------------------------------

def get_year_id(year: int) -> int:
    """Map a calendar year (e.g. 2010) to its surrogate key in the `years` table."""
    cur = _get_conn().cursor()
    cur.execute("SELECT year_id FROM years WHERE year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Year {year} not present in database")
    return row[0]


def get_metric_id(metric_name: str) -> int:
    """Return the primary-key ID for a metric such as 'new_cases_filed'."""
    cur = _get_conn().cursor()
    cur.execute("SELECT metric_id FROM metrics WHERE name = ?;", (metric_name,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Metric '{metric_name}' not present in database")
    return row[0]

# ---------------------------------------------------------------------------
# Numeric fact fetcher (requires IDs, hence multi-hop)
# ---------------------------------------------------------------------------

def get_asbestos_value_by_ids(year_id: int, metric_id: int) -> int:
    """Retrieve the numeric value from `asbestos_stats` for the given IDs."""
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT value
        FROM   asbestos_stats
        WHERE  year_id   = ?
        AND    metric_id = ?
        """,
        (year_id, metric_id),
    )
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"No asbestos stat for year_id={year_id}, metric_id={metric_id}")
    return row[0]

# ---------------------------------------------------------------------------
# Convenience wrappers (single-hop – *not* necessary for the reference plan)
# ---------------------------------------------------------------------------

def get_asbestos_new_cases_filed(year: int) -> int:
    """Return the number of new asbestos cases filed in the given year."""
    return get_asbestos_value_by_ids(get_year_id(year), get_metric_id("new_cases_filed"))


def get_asbestos_total_cases(year: int) -> int:
    """Return the total number of asbestos cases outstanding at year-end."""
    return get_asbestos_value_by_ids(get_year_id(year), get_metric_id("total_cases"))

# ---------------------------------------------------------------------------
# ‑--- Decoy / distraction tools  ‑---
# ---------------------------------------------------------------------------

def list_regions() -> List[str]:
    """Return a list of all regions present in the `asbestos_region_stats` table."""
    cur = _get_conn().cursor()
    cur.execute("SELECT DISTINCT region FROM asbestos_region_stats ORDER BY region;")
    return [r for (r,) in cur.fetchall()]


def get_region_outstanding_cases(region: str, year: int) -> Optional[int]:
    """Return outstanding asbestos cases for a specific region and year, if any."""
    year_id = get_year_id(year)
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT outstanding
        FROM   asbestos_region_stats
        WHERE  region  = ?
        AND    year_id = ?;
        """,
        (region, year_id),
    )
    row = cur.fetchone()
    return None if row is None else row[0]


def get_litigation_costs(year: int) -> float:
    """Return the litigation defence costs (in million USD) for a given year."""
    year_id = get_year_id(year)
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT cost_mus FROM litigation_costs WHERE year_id = ?;",
        (year_id,),
    )
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"No litigation cost data for year {year}")
    return row[0]

# ---------------------------------------------------------------------------
# Public export list
# ---------------------------------------------------------------------------
__all__ = [
    # Core tools
    "get_year_id",
    "get_metric_id",
    "get_asbestos_value_by_ids",
    # Convenience wrappers
    "get_asbestos_new_cases_filed",
    "get_asbestos_total_cases",
    # Decoy tools
    "list_regions",
    "get_region_outstanding_cases",
    "get_litigation_costs",
]