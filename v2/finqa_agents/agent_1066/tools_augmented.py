"""
A richer, *augmented* toolset that works with the more complex database
built by `synthetic_db_generator_augmented.py`.

Design philosophy
-----------------
1. Low-level DB access is still hidden – every public callable is an
   abstraction that performs exactly *one* conceptual operation.
2. The authoritative solution chain now **requires at least four tool
   invocations**:
      a) fetch annual shipment volume (in *millions*)
      b) convert to billions
      c) fetch the year-over-year % change
      d) compute the excess decline relative to a 100-billion baseline
   Additional helpers exist so that an agent can choose different paths
   (e.g. explicitly computing the excess via a dedicated tool).
3. Several *distractor* tools expose plausible but unnecessary data to
   raise the risk of wrong branches during tool selection.
"""

import sqlite3
from functools import lru_cache
from typing import List

DB_PATH = "synthetic_finance.db"  # must match the path used by the generator

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################


def _run_scalar(query: str, params: tuple):
    """Execute a SELECT that is expected to yield exactly one row / one column.
    Returns that scalar value already converted to a Python type.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for parameters: %s" % (params,))
        return row[0]


def _run_vector(query: str, params: tuple) -> List[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tool functions
###############################################################################


@lru_cache(maxsize=None)
def get_annual_shipment_units_million(product_name: str, year: int) -> float:
    """Return the annual shipment volume **in million units** for the given
    product and calendar year.
    Example: get_annual_shipment_units_million("cigarettes", 2016) → 122900.0
    """
    query = (
        """
        SELECT sa.units_million
          FROM shipments_annual sa
          JOIN products p ON p.id = sa.product_id
         WHERE p.name = ? AND sa.year = ?
        """
    )
    return float(_run_scalar(query, (product_name, year)))


def convert_million_to_billion(units_million: float) -> float:
    """Utility conversion because the authoritative answer is expressed in
    billions while the DB stores *million* units.
    """
    return units_million / 1000.0


@lru_cache(maxsize=None)
def get_yoy_percent_change(product_name: str, year: int) -> float:
    """Return the signed year-over-year percentage change for *year*.
    Negative numbers mean a decline.  Data are stored in `yoy_pct_changes`.
    """
    query = (
        """
        SELECT yc.pct_change
          FROM yoy_pct_changes yc
          JOIN products p ON p.id = yc.product_id
         WHERE p.name = ? AND yc.year = ?
        """
    )
    return float(_run_scalar(query, (product_name, year)))


def get_baseline_total_volume() -> float:
    """Return the implicit 100-billion baseline referenced in the 10-K.
    The value is *fixed* in our synthetic setting so no DB access needed.
    """
    return 100.0


def compute_excess_above_baseline(volume_billion: float, baseline_billion: float) -> float:
    """Helper that simply subtracts the baseline from the observed volume.
    Provided as a separate tool so the agent can (and must) chain calls.
    """
    return volume_billion - baseline_billion


def apply_percent_change_to_excess(excess: float, percent_change: float, reference_volume: float) -> float:
    """Apply *again* the given percent change (as absolute positive number)
    to an excess volume using the domain-specific formula documented in the
    initial solution.

        result = excess - (percent_change / 100) * reference_volume
    """
    return excess - (percent_change / 100.0) * reference_volume

###############################################################################
# Distractor / context-rich utilities (not required for the golden answer)
###############################################################################


def list_all_products_by_segment(segment: str) -> List[str]:
    """Return every product name that belongs to a segment (smokeable, wine …).
    *Irrelevant* for the cigarette shipment projection but looks useful.
    """
    query = "SELECT name FROM products WHERE segment = ? ORDER BY name;"
    rows = _run_vector(query, (segment,))
    return [r[0] for r in rows]


def get_quarterly_shipment_sum_million(product_name: str, year: int) -> float:
    """Sum of quarterly shipments for the specified product/year – a tempting
    but misleading shortcut because quarterly data are *noise*.
    """
    query = (
        """
        SELECT SUM(sq.units_million)
          FROM shipments_quarterly sq
          JOIN products p ON p.id = sq.product_id
         WHERE p.name = ? AND sq.year = ?
        """
    )
    return float(_run_scalar(query, (product_name, year)))
