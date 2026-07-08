import sqlite3
from typing import List, Optional, Union

"""
A richer set of tools that sits on top of the *augmented* version of the synthetic
finance database (synthetic_finance.db).

The overall idea is to expose granular, composable helpers rather than a single
"give-me-the-answer" routine.  A successful agent has to chain several of these
APIs:
   1. Discover the available plan categories (noise included)
   2. Pick the relevant category ("total") and locate its internal ID
   3. Explore which metrics are stored for that (year, category) pair
   4. Retrieve the numerical values for the two pivotal metrics:
        – "to_be_issued"
        – "remaining_available"
   5. Perform the final comparison in-memory

A number of tangential tools and noisy categories/metrics are present to make
straight-line reasoning less trivial.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Open a *read-only* SQLite connection (protects the fixture)."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


def _to_python_number(val: Union[int, float, str]) -> Union[int, float]:
    """Cast SQLite value to an int whenever that is lossless, else float."""
    if isinstance(val, (int, float)):
        # If the value is something like 5941210.0 we treat it as int
        if isinstance(val, float) and val.is_integer():
            return int(val)
        return val

    # Fall back to string parsing—should rarely occur
    try:
        as_float = float(val)
        if as_float.is_integer():
            return int(as_float)
        return as_float
    except ValueError:
        raise TypeError(f"Cannot coerce DB value {val!r} to a number")


# ---------------------------------------------------------------------------
#                      TOOLS EXPOSED TO THE LANGUAGE MODEL
# ---------------------------------------------------------------------------


def list_fiscal_years() -> List[int]:
    """Return all fiscal years present in the disclosure database (ascending)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM fiscal_years ORDER BY year;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def list_plan_categories() -> List[str]:
    """Return the *names* of every plan category recorded in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM plan_categories ORDER BY name;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_plan_category_id(name: str) -> Optional[int]:
    """Translate a category *name* (e.g. "total") into its internal numeric id."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM plan_categories WHERE name = ?;", (name,))
        row = cur.fetchone()
    return row[0] if row else None


def list_metrics_for_pair(year: int, category_name: str) -> List[str]:
    """Enumerate every metric stored for the given (year, category) pair."""
    cat_id = get_plan_category_id(category_name)
    if cat_id is None:
        return []

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_name
            FROM equity_plan_metrics
            WHERE fiscal_year = ? AND plan_category_id = ?
            ORDER BY metric_name;
            """,
            (year, cat_id),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_metric_value(year: int, category_name: str, metric_name: str) -> Optional[Union[int, float]]:
    """Return the *numeric* value of a metric for a (year, category) pair.

    If the triple is absent, returns ``None``.
    """
    cat_id = get_plan_category_id(category_name)
    if cat_id is None:
        return None

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_value
            FROM equity_plan_metrics
            WHERE fiscal_year = ? AND plan_category_id = ? AND metric_name = ?;
            """,
            (year, cat_id, metric_name),
        )
        row = cur.fetchone()

    return _to_python_number(row[0]) if row else None


# ---------------------------------------------------------------------------
#               A COUPLE OF CONVENIENCE / POTENTIALLY MISLEADING TOOLS
# ---------------------------------------------------------------------------


def get_weighted_average_price(year: int, category_name: str) -> Optional[float]:
    """Return the weighted-average exercise price (noise metric)."""
    value = get_metric_value(year, category_name, "weighted_avg_price")
    # `None` propagates, otherwise assure float type
    return float(value) if value is not None else None


def is_category_approved(category_name: str) -> Optional[bool]:
    """Tell whether the category was *approved by security holders* (boolean)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT approved FROM plan_categories WHERE name = ?;", (category_name,)
        )
        row = cur.fetchone()
    if row is None:
        return None
    return bool(row[0])


# The public symbol list helps external runners to discover what is available
__all__ = [
    "list_fiscal_years",
    "list_plan_categories",
    "get_plan_category_id",
    "list_metrics_for_pair",
    "get_metric_value",
    "get_weighted_average_price",
    "is_category_approved",
]