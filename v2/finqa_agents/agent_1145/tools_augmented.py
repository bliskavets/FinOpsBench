import os
import sqlite3
from typing import List, Tuple, Optional, Dict

"""
A richer toolset that exposes *only limited*, well-defined entry points for an
LM-agent to interrogate the **augmented** synthetic database produced by
`synthetic_db_generator_augmented.py`.

The main goals of this module are:
1. Keep raw SQL away from the agent.
2. Force the agent to do several hops of reasoning / composition in order to
   arrive at the correct answer.
3. Inject a handful of misleading helper functions so that naïve agents might
   follow the wrong bread-crumbs.
"""

# ---------------------------------------------------------------------------
# Location of the database file
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers – *not* exposed to the agent directly
# ---------------------------------------------------------------------------

def _query_rows(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Return list of rows for a given SELECT statement."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()


def _query_scalar(sql: str, params: Tuple = ()) -> Optional[int]:
    """Return the first column of the first row or None."""
    rows = _query_rows(sql, params)
    return None if not rows else rows[0][0]


# ---------------------------------------------------------------------------
#  Exposed tools (documented – these names will be visible to the agent)
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return fiscal years for which *any* data exist in the DB."""
    rows = _query_rows("SELECT DISTINCT year FROM year_summary ORDER BY year;")
    return [r[0] for r in rows]


def list_categories_for_classification(year: int, classification: str) -> List[str]:
    """Return category labels for a given year / classification combo.

    classification must be exactly one of:
        • 'long_term'
        • 'current_component'
        • 'short_term_only'
        • 'noise'
    """
    rows = _query_rows(
        """
        SELECT c.label
          FROM obligation_amounts oa
          JOIN categories c ON c.id = oa.category_id
         WHERE oa.year = ? AND oa.classification = ?
         ORDER BY c.label;
        """,
        (year, classification),
    )
    return [r[0] for r in rows]


def get_amount(year: int, category_label: str) -> Optional[int]:
    """Fetch `amount_thousands` for (year, category_label).
    Returns None if the pair does not exist.
    """
    return _query_scalar(
        """
        SELECT amount_thousands
          FROM obligation_amounts oa
          JOIN categories c ON c.id = oa.category_id
         WHERE oa.year = ? AND c.label = ?;
        """,
        (year, category_label),
    )


def sum_amounts_for_classification(year: int, classification: str) -> int:
    """Aggregate (SUM) amounts for the requested classification.

    Returns 0 if no matching rows exist so that the caller can still do math
    without exploding.
    """
    val = _query_scalar(
        """
        SELECT SUM(amount_thousands)
          FROM obligation_amounts
         WHERE year = ? AND classification = ?;
        """,
        (year, classification),
    )
    return 0 if val is None else int(val)


def read_year_summary(year: int) -> Optional[Dict[str, int]]:
    """Return a mapping with keys { 'total_outstanding', 'current_component' }.
    When the year is absent, returns None.
    """
    row = _query_rows(
        "SELECT total_outstanding, current_component FROM year_summary WHERE year = ?;",
        (year,),
    )
    if not row:
        return None
    tot, cur = row[0]
    return {"total_outstanding": int(tot), "current_component": int(cur)}


# ---------------------------------------------------------------------------
#  Generic math helpers – help an agent do minor arithmetic without relying on
#  chain-of-thought exposure.
# ---------------------------------------------------------------------------

def compute_percentage(numerator: int, denominator: int, precision: int = 2) -> float:
    """Return a percentage rounded to `precision` decimal places."""
    if denominator == 0:
        raise ValueError("Denominator must be non-zero.")
    pct = (numerator / denominator) * 100.0
    return round(pct, precision)


# ---------------------------------------------------------------------------
#  EXTRA (distractor) TOOLS – These are valid but *not* necessary for solving
#  the main task.  They exist to lengthen the action space.
# ---------------------------------------------------------------------------

def get_short_term_only_total(year: int) -> int:
    """Return the aggregate of all `short_term_only` obligations for the year.
    Not useful for computing the required percentage but could mislead.
    """
    return sum_amounts_for_classification(year, "short_term_only")


def list_noise_categories(year: int) -> List[str]:
    """Return the labels of rows whose classification == 'noise'."""
    return list_categories_for_classification(year, "noise")
