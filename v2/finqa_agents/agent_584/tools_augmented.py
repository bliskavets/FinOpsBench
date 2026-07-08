import sqlite3
from typing import List, Dict, Any, Tuple, Union

"""
Tools Augmented – tools_augmented.py
-----------------------------------
This module exposes a broader – and slightly more granular – collection of
helper functions ("tools") that an autonomous agent can call to retrieve
information from the *augmented* synthetic SQLite database produced by
`synthetic_db_generator_augmented.py`.

The design goal is two-fold:
1. Keep the ground-truth information required to compute the answer easily
   reachable *through* the tool layer, albeit in multiple hops.
2. Surround that path with additional yet plausible functionality so an
   agent has to decide which tools and data are relevant.

All public functions are synchronous, side-effect-free and use only simple
Python types (ints, strings, lists, dicts) so that they can be wrapped by
a tool-calling framework.
"""

_DB_PATH: str = "synthetic_finance.db"  # default file name generated earlier

# ─────────────────────────────────────────────────────────────────────────────
# Internal SQL helpers (NOT exposed as tools)
# ─────────────────────────────────────────────────────────────────────────────

def _fetch_all(query: str, params: Tuple = ()) -> List[tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetch_one(query: str, params: Tuple) -> Union[Any, None]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


# ─────────────────────────────────────────────────────────────────────────────
# Public tool functions
# ─────────────────────────────────────────────────────────────────────────────

def list_divisions() -> List[str]:
    """Return the names of all business divisions stored in the database."""
    rows = _fetch_all("SELECT name FROM divisions ORDER BY name ASC")
    return [r[0] for r in rows]


def get_available_metrics(division_name: str) -> List[str]:
    """List all metric names recorded for the given division (any year)."""
    rows = _fetch_all(
        """
        SELECT DISTINCT metric_name
        FROM financial_metrics fm
        JOIN divisions d ON d.id = fm.division_id
        WHERE d.name = ?
        ORDER BY metric_name
        """,
        (division_name,),
    )
    return [r[0] for r in rows]


def get_available_years_for_metric(division_name: str, metric_name: str) -> List[int]:
    """Return the list of years for which *metric_name* exists for *division*."""
    rows = _fetch_all(
        """
        SELECT year
        FROM financial_metrics fm
        JOIN divisions d ON d.id = fm.division_id
        WHERE d.name = ? AND fm.metric_name = ?
        ORDER BY year
        """,
        (division_name, metric_name),
    )
    return [int(r[0]) for r in rows]


def get_metric_value(division_name: str, year: int, metric_name: str) -> int:
    """Fetch the numeric *value* for the specified division/year/metric."""
    val = _fetch_one(
        """
        SELECT value
        FROM financial_metrics fm
        JOIN divisions d ON d.id = fm.division_id
        WHERE d.name = ? AND fm.year = ? AND fm.metric_name = ?
        """,
        (division_name, year, metric_name),
    )
    if val is None:
        raise ValueError(
            f"No data found for division='{division_name}', year={year}, metric='{metric_name}'."
        )
    return int(val)


def get_quarterly_sales(division_name: str, year: int) -> List[int]:
    """
    Return a list of the four quarterly *net-sales* values for *division_name*
    in *year*.
    """
    rows = _fetch_all(
        """
        SELECT quarter, value
        FROM quarterly_sales qs
        JOIN divisions d ON d.id = qs.division_id
        WHERE d.name = ? AND qs.year = ?
        ORDER BY quarter
        """,
        (division_name, year),
    )
    if not rows:
        raise ValueError(f"No quarterly sales found for {division_name} in {year}.")
    # Ensure the quarters are 1-4 in order.
    return [int(val) for (_, val) in rows]


def compute_average(values: List[int]) -> float:
    """Return the arithmetic mean of the provided numeric *values*."""
    if not values:
        raise ValueError("compute_average() received an empty list.")
    return sum(values) / len(values)


# ─────────────────────────────────────────────────────────────────────────────
# Convenience wrappers (secondary – might distract an agent)
# ─────────────────────────────────────────────────────────────────────────────

def sum_quarterly_sales(values: List[int]) -> int:
    """Utility that sums a list of four quarterly values into a full-year total."""
    return int(sum(values))


def get_full_year_net_sales_via_quarters(division_name: str, year: int) -> int:
    """
    Compute the annual net-sales total by first retrieving the four quarterly
    values (using `get_quarterly_sales`) and then summing them.
    """
    quarters = get_quarterly_sales(division_name, year)
    return sum_quarterly_sales(quarters)


# The following tool provides a *direct* one-hop retrieval for MST legacy data
# (included to maintain backward compatibility) – an agent *could* use it to
# skip the richer schema but would first need to guess that such a shortcut
# exists.

def get_mst_net_sales_legacy(year: int) -> int:
    """Return MST net-sales (millions) for *year* from the legacy table."""
    val = _fetch_one(
        "SELECT net_sales_millions FROM mst_financials WHERE year = ?", (year,)
    )
    if val is None:
        raise ValueError(f"Legacy table missing MST data for {year}.")
    return int(val)
