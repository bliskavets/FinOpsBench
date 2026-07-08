import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
A richer ― and slightly more treacherous ― tool layer that sits on top of the
*augmented* synthetic finance database generated in
`synthetic_db_generator_augmented.py`.

The real route to the solution requires several hops:
1) list the *retail* revenue-variance categories;
2) among them, identify the category-ids that correspond to "Base Revenue" and
   "Volume/Weather";
3) look-up the 2007 variance amounts for those ids;
4) derive the requested percentage; and finally
5) round it to the nearest 5-percent increment.

A handful of additional convenience / distraction tools are provided as red
herrings – they expose data that is *not* necessary (or even misleading) for
this specific task, forcing an agent to plan carefully rather than greedily
call the first tool that *sounds* related.
"""

###############################################################################
# Internal helpers (not exposed as tools)                                     #
###############################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic DB."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


###############################################################################
# Core tools that *can* lead to the answer                                    #
###############################################################################

def list_revenue_categories_by_segment(segment: str) -> List[Tuple[int, str]]:
    """Return a list of (category_id, name) pairs that belong to *segment*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, name
              FROM revenue_categories
             WHERE LOWER(segment) = LOWER(?)
             ORDER BY name;
            """,
            (segment,),
        )
        return [(int(row[0]), str(row[1])) for row in cur.fetchall()]


def fetch_variance_amount_by_category_id(category_id: int, fiscal_year: int) -> float:
    """Return the variance amount (in millions) for *category_id* & *fiscal_year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
              FROM revenue_variances
             WHERE category_id = ?
               AND fiscal_year = ?
             LIMIT 1;
            """,
            (category_id, fiscal_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No variance recorded for category_id={category_id} in fiscal_year={fiscal_year}."
            )
        return float(row[0])


def round_to_nearest_five(percent_value: float) -> int:
    """Round *percent_value* to the nearest multiple of five and return it as int."""
    return int(5 * round(percent_value / 5))


###############################################################################
# Supplementary / decoy tools (not needed for the correct plan)               #
###############################################################################

def list_all_segments() -> List[str]:
    """Return the distinct list of business segments present in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT segment FROM revenue_categories ORDER BY segment;")
        return [row[0] for row in cur.fetchall()]


def get_top_variance_categories(fiscal_year: int, n: int = 5) -> List[Tuple[str, float]]:
    """Return the *n* categories with the largest (absolute) variances for *year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT rc.name, rv.amount_millions
              FROM revenue_variances AS rv
              JOIN revenue_categories AS rc ON rc.id = rv.category_id
             WHERE rv.fiscal_year = ?
             ORDER BY ABS(rv.amount_millions) DESC
             LIMIT ?;
            """,
            (fiscal_year, n),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]


def fetch_total_variance_for_segment(segment: str, fiscal_year: int) -> float:
    """Return the *sum* of variances for all categories in *segment* for *year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(rv.amount_millions)
              FROM revenue_variances AS rv
              JOIN revenue_categories AS rc ON rc.id = rv.category_id
             WHERE LOWER(rc.segment) = LOWER(?)
               AND rv.fiscal_year = ?;
            """,
            (segment, fiscal_year),
        )
        row = cur.fetchone()
        return float(row[0] or 0.0)
