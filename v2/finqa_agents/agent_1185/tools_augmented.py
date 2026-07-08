import os
import sqlite3
from functools import lru_cache
from typing import List, Tuple, Union

"""
An *augmented* collection of tools that allow an agent to navigate the richer
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.

The schema (recap)
------------------
ratings_metadata(id, rating_label, min_scale, max_scale, is_junk)
products(id, product_name)
exposures(id, product_id, rating_id, fiscal_year, pct_of_total)

Primary objective
=================
Determine the percentage share of **junk-rated** derivative receivables in
fiscal-year 2017.  The answer is the sum of the exposure percentages of every
rating bucket whose `is_junk = 1`, limited to the product
`"derivative_receivable"` and `fiscal_year = 2017`.

We purposefully expose the minimum building blocks so that an agent has to
perform several reasoning / tool-calling hops:
  1. Discover available products.
  2. Pick the relevant product ("derivative_receivable").
  3. Retrieve all rating buckets linked to that product for 2017.
  4. For each bucket, check whether it is junk.
  5. For the junk ones, obtain the percentage and aggregate.

There are also *distractor* tools that surface data for other products or
author unrelated statistical summaries.
"""

###############################################################################
# Internal helpers – DB connection & util                                    #
###############################################################################

def _db_path() -> str:
    """Locate the SQLite database via ENV override or default name."""
    return os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


@lru_cache(maxsize=1)
def _conn() -> sqlite3.Connection:
    """Return a cached SQLite connection for performance & determinism."""
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# Main – tools that are *potentially* useful to the agent                    #
###############################################################################

def get_product_names() -> List[str]:
    """Return a list of all product names present in the dataset."""
    cur = _conn().execute("SELECT product_name FROM products ORDER BY product_name")
    return [r[0] for r in cur.fetchall()]


def list_ratings_for_product_year(product_name: str, year: int) -> List[str]:
    """List distinct rating labels linked to *product_name* in *year*.

    Parameters
    ----------
    product_name : str
        Exact product name as stored in the DB (case-insensitive).
    year : int
        Fiscal year of interest (e.g. 2017, 2018 …).
    """
    cur = _conn().execute(
        """
        SELECT DISTINCT rm.rating_label
        FROM exposures e
        JOIN products  p  ON p.id  = e.product_id
        JOIN ratings_metadata rm ON rm.id = e.rating_id
        WHERE lower(p.product_name) = lower(?)
          AND e.fiscal_year = ?
        ORDER BY rm.rating_label
        """,
        (product_name, year),
    )
    return [row[0] for row in cur.fetchall()]


def is_rating_junk(rating_label: str) -> bool:
    """Return True if the rating bucket is classified as junk (< BBB-)."""
    cur = _conn().execute(
        "SELECT is_junk FROM ratings_metadata WHERE lower(rating_label) = lower(?)",
        (rating_label,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown rating label: {rating_label}")
    return bool(row[0])


def get_exposure_percentage(product_name: str, rating_label: str, year: int) -> Union[int, float]:
    """Retrieve the exposure percentage for a *single* rating bucket.

    Returns a numeric value (int or float depending on DB precision).
    """
    cur = _conn().execute(
        """
        SELECT e.pct_of_total
        FROM exposures e
        JOIN products  p  ON p.id  = e.product_id
        JOIN ratings_metadata rm ON rm.id = e.rating_id
        WHERE lower(p.product_name)  = lower(?)
          AND lower(rm.rating_label) = lower(?)
          AND e.fiscal_year          = ?
        """,
        (product_name, rating_label, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("No exposure record found for the given query parameters.")
    return row[0]

###############################################################################
# Additional / distractor tools – not required for correct answer            #
###############################################################################

def get_average_product_exposure_for_year(year: int) -> float:
    """Return the *average* (mean) exposure percentage across *all* products
    and rating buckets for the given fiscal year.  Mostly a distractor.
    """
    cur = _conn().execute(
        "SELECT AVG(pct_of_total) FROM exposures WHERE fiscal_year = ?", (year,)
    )
    return cur.fetchone()[0]


def list_investment_grade_ratings() -> List[str]:
    """Return rating labels that are *not* junk (investment-grade)."""
    cur = _conn().execute("SELECT rating_label FROM ratings_metadata WHERE is_junk = 0")
    return [row[0] for row in cur.fetchall()]
