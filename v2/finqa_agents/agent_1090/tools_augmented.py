"""tools_augmented.py – higher-level helper functions that an agent can call.

The module exposes human-readable *tools* (plain Python callables) that hide all
SQL details behind a stable API.  They operate on the **augmented** synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

The design goal is to require an agent to combine several tools in sequence in
order to recover the information needed to answer the evaluation question.  At
the same time, we keep each individual tool simple, deterministic and free of
side-effects.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

###############################################################################
# Internal helpers                                                            #
###############################################################################

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


###############################################################################
# Publicly exposed TOOLS (functions)                                          #
###############################################################################

# ---------------------------------------------------------------------------
# Dimension-lookup helpers – force the agent to resolve surrogate keys first.
# ---------------------------------------------------------------------------

def get_product_category_id(category_name: str) -> int:
    """Return the numeric *id* of the product category having the given name.

    Example:
        >>> get_product_category_id("Printing Papers")
        1
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT id
              FROM product_categories
             WHERE lower(name) = lower(?)
            """,
            (category_name.strip(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No product category named '{category_name}'.")
        return int(row[0])


def get_region_id(region_name: str) -> int:
    """Return the numeric *id* of the geographical region named `region_name`."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT id FROM regions WHERE lower(name) = lower(?)
            """,
            (region_name.strip(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No region named '{region_name}'.")
        return int(row[0])


# ---------------------------------------------------------------------------
# Core financial-metric accessors.
# ---------------------------------------------------------------------------

def get_global_metric_millions(product_category_id: int, year: int, metric_name: str) -> float:
    """Return a *global* metric (in millions USD) for a product category & year.

    Parameters
    ----------
    product_category_id : int
        Surrogate key referencing `product_categories.id`.
    year : int
    metric_name : str
        e.g. "sales", "operating_profit" … (case-insensitive).
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT value_millions
              FROM financial_metrics
             WHERE product_category_id = ?
               AND year = ?
               AND lower(metric_name) = lower(?)
            """,
            (product_category_id, year, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric_name}' for product_id={product_category_id} year={year} not found."
            )
        return float(row[0])


def get_regional_sales_billion(region_id: int, product_category_id: int, year: int) -> float:
    """Return *regional* product sales (in **billions** USD)."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount_billion
              FROM region_product_sales
             WHERE region_id = ?
               AND product_category_id = ?
               AND year = ?
            """,
            (region_id, product_category_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Sales for region_id={region_id}, product_id={product_category_id}, year={year} not found."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Conversion / calculation utilities (stateless, deterministic).
# ---------------------------------------------------------------------------

def convert_billions_to_millions(amount_billion: Union[int, float]) -> float:
    """Convert an amount expressed in **billions** USD to **millions** USD."""
    return float(amount_billion) * 1000.0


def calculate_percentage(part: Union[int, float], whole: Union[int, float]) -> int:
    """Return the rounded (nearest integer) percentage of `part` w.r.t `whole`."""
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero when computing a percentage.")
    return round(100 * float(part) / float(whole))


# ---------------------------------------------------------------------------
# Additional *distractor* helper tools (not required by the correct plan).
# Provided to increase the search space for the agent.
# ---------------------------------------------------------------------------

def list_available_product_categories() -> List[str]:
    """Return the list of all product category names present in the DB."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT name FROM product_categories ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def list_regions() -> List[str]:
    """Return every geographical region name stored in the DB."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT name FROM regions ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_random_metric_value(year: int) -> Tuple[str, float]:
    """Return *one* random (metric_name, value) pair for the given year.

    This tool is **useless** for solving the evaluation question but may lure a
    naive agent into unproductive exploration paths.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT metric_name, value_millions
              FROM financial_metrics
             WHERE year = ?
             ORDER BY RANDOM()
             LIMIT 1;
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No metric found for year {year} (database issue).")
        return row[0], float(row[1])
