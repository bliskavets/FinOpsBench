import sqlite3
from typing import List, Union, Optional

"""
A richer toolset exposing higher-level, human-friendly functions that sit on top
of the augmented synthetic database (synthetic_finance.db).

Tool design philosophy
----------------------
1.  Keep *direct* SQL access hidden from the agent.  Each function is a narrowly
    scoped helper a human analyst in a finance team might have at hand.
2.  Provide *multiple* hops to the ground-truth answer so the agent needs to
    compose several calls.
3.  Add a handful of distracting utilities that relate to tangibles so that an
    uncareful agent might go down a wrong path.
"""

DB_PATH = "synthetic_finance.db"

###########################################################################
# CATEGORY-LEVEL UTILITIES                                                #
###########################################################################

def get_category_id_by_name(display_name: str, db_path: Optional[str] = None) -> int:
    """Return the internal *category_id* for a given display name.

    Example
    -------
    >>> cat_id = get_category_id_by_name("purchased technology")
    """
    database = db_path or DB_PATH
    with sqlite3.connect(database) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
            FROM intangible_asset_categories
            WHERE lower(display_name) = lower(?)
            LIMIT 1;
            """,
            (display_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category '{display_name}' not found in database.")
        return int(row[0])


def get_category_basic_info(category_id: int, db_path: Optional[str] = None) -> dict:
    """Return basic details (display_name, code, asset_family) for a given id."""
    database = db_path or DB_PATH
    with sqlite3.connect(database) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT display_name, category_code, asset_family
            FROM intangible_asset_categories
            WHERE id = ?;
            """,
            (category_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category id {category_id} not present.")
        return {"display_name": row[0], "category_code": row[1], "asset_family": row[2]}

###########################################################################
# METRIC-LEVEL UTILITIES                                                 #
###########################################################################

def list_available_metrics(category_id: int, db_path: Optional[str] = None) -> List[str]:
    """Return a list of *metric_name*s stored for the specified category."""
    database = db_path or DB_PATH
    with sqlite3.connect(database) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT metric_name
            FROM intangible_asset_metrics
            WHERE category_id = ?
            ORDER BY metric_name;
            """,
            (category_id,),
        )
        return [row[0] for row in cur.fetchall()]


def fetch_metric_value(category_id: int, metric_name: str, fiscal_year: Optional[int] = None,
                       db_path: Optional[str] = None) -> Union[int, float]:
    """Retrieve *metric_value* for a given category/metric combination.

    If fiscal_year is provided, fetch the metric for that year; otherwise the
    most recent record is returned.
    """
    database = db_path or DB_PATH
    with sqlite3.connect(database) as conn:
        cur = conn.cursor()
        if fiscal_year is None:
            cur.execute(
                """
                SELECT metric_value
                FROM intangible_asset_metrics
                WHERE category_id = ? AND lower(metric_name) = lower(?)
                ORDER BY fiscal_year DESC
                LIMIT 1;
                """,
                (category_id, metric_name),
            )
        else:
            cur.execute(
                """
                SELECT metric_value
                FROM intangible_asset_metrics
                WHERE category_id = ? AND lower(metric_name) = lower(?) AND fiscal_year = ?
                LIMIT 1;
                """,
                (category_id, metric_name, fiscal_year),
            )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric_name}' for category_id {category_id} not found (year={fiscal_year})."
            )
        return float(row[0])

###########################################################################
# FINANCIAL COMPUTATION UTILITIES                                        #
###########################################################################

def compute_straight_line_amortization_percentage(useful_life_years: float) -> str:
    """Convert *useful_life_years* into an average annual expense percentage.

    Returns a string formatted to one decimal place with a trailing '%',
    e.g. "16.7%".
    """
    if useful_life_years <= 0:
        raise ValueError("Useful life must be positive.")
    pct = 100.0 / useful_life_years
    return f"{pct:.1f}%"

###########################################################################
# DISTRACTOR UTILITIES (related to tangibles)                            #
###########################################################################

def get_tangible_asset_depreciation_rate(asset_type: str, db_path: Optional[str] = None) -> str:
    """Return the straight-line depreciation rate for a tangible *asset_type*.

    This utility is *irrelevant* for the current question but is intentionally
    exposed as a red herring.
    """
    database = db_path or DB_PATH
    with sqlite3.connect(database) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT dep_rate_pct
            FROM tangible_asset_depreciation
            WHERE lower(asset_type) = lower(?)
            LIMIT 1;
            """,
            (asset_type,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Tangible asset '{asset_type}' not found.")
        return f"{row[0]:.1f}%"