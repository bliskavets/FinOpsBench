"""tools_augmented.py
A richer toolbox for interacting with the augmented synthetic_finance.db produced by
synthetic_db_generator_augmented.py.  The design purposefully exposes several
atomic utilities so that answering the target business question requires the
agent to orchestrate at least two tool calls (retrieve → derive → compare),
rather than receiving the final result from a single helper.

Only a subset of the tools are strictly necessary to reach the correct answer.
The remainder are benign distractions that an uninformed agent might choose
erroneously.
"""

from typing import List, Dict, Union
import sqlite3
import random

DB_PATH = "synthetic_finance.db"  # default path used throughout the environment

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _query_rows(query: str, params: tuple = ()) -> List[tuple]:
    """Return a list of rows for the given SQL query."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _query_scalar(query: str, params: tuple = ()) -> Union[int, float, None]:
    rows = _query_rows(query, params)
    return rows[0][0] if rows else None

# ---------------------------------------------------------------------------
# Public-facing tools
# ---------------------------------------------------------------------------

def list_all_segments() -> List[str]:
    """
   Return a list of all business segments present in the finance database.
   Useful for discovery.  Example output: ["Alumina", "Aerospace"]
    """
    rows = _query_rows("SELECT name FROM segments ORDER BY name;")
    return [r[0] for r in rows]


def list_all_categories() -> List[str]:
    """
   Return every revenue / cost category stored in the database.  Example entries
    include "intersegment sales", "total sales", "marketing spend", etc.
    """
    rows = _query_rows("SELECT name FROM categories ORDER BY name;")
    return [r[0] for r in rows]


def get_amount(segment: str, category: str, year: int) -> float:
    """
    Fetch the *amount* (in millions of USD) for the specified segment, category
    and fiscal year.

    Example:
        >>> get_amount("Alumina", "intersegment sales", 2014)
        1941.0
    """
    sql = (
        """
        SELECT s.amount
        FROM sales AS s
        JOIN segments  AS seg  ON seg.id  = s.segment_id
        JOIN categories AS cat ON cat.id = s.category_id
        WHERE seg.name = ? AND cat.name = ? AND s.year = ?
        """
    )
    amount = _query_scalar(sql, (segment, category, year))
    if amount is None:
        raise ValueError(
            f"No entry found for segment='{segment}', category='{category}', year={year}."
        )
    return float(amount)


def compute_category_share(segment: str, numerator_category: str, denominator_category: str, year: int) -> float:
    """
    Compute the percentage share (0-100) of *numerator_category* relative to
    *denominator_category* for a given segment and year.

    The value is rounded to four decimal places.

    Example:
        >>> compute_category_share("Alumina", "intersegment sales", "total sales", 2013)
        40.1657
    """
    num = get_amount(segment, numerator_category, year)
    denom = get_amount(segment, denominator_category, year)
    if denom == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute share.")
    return round(num / denom * 100, 4)

# ------------------------------ Distraction tools ------------------------------

def get_marketing_spend(segment: str, year: int) -> float:
    """
   Return the marketing spend amount for *segment* in *year* if available, else
    raise an error.  This metric is *irrelevant* to the core business question
    but may appear tempting.
    """
    return get_amount(segment, "marketing spend", year)


def get_random_financial_metric(segment: str, year: int) -> float:
    """
    Handy toy utility that yields a random financial metric (generated on the
    fly).  Absolutely unrelated to the target calculation – exists purely to
    increase the agent's action space.
    """
    rng = random.Random( (hash(segment) ^ year) & 0xFFFFFFFF )
    return rng.uniform(0, 10000)
