import sqlite3
from typing import List, Tuple, Optional

"""
A richer toolset that sits on top of the augmented synthetic_finance.db schema.
The goal is to force an agent to chain several function calls before it can
obtain the final numerical answer.

DB schema recap (see synthetic_db_generator_augmented.py):
---------------------------------------------------------
asset_classes(id INTEGER PK, name TEXT UNIQUE, category TEXT)
plan_types(id INTEGER PK, name TEXT UNIQUE)
plan_years(id INTEGER PK, plan_type_id INTEGER, fiscal_year INTEGER)
permitted_ranges(id INTEGER PK,
                 asset_class_id INTEGER,
                 plan_year_id INTEGER,
                 min_percent INTEGER,
                 max_percent INTEGER)

The public API below deliberately breaks the retrieval path into
small-grained hops so that two-plus hops are required.
"""

DB_PATH = "synthetic_finance.db"  # default location used by generators

# ---------------------------------------------------------------------------
# Low level helper – NOT exposed to the agent (underscore-prefixed)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Internal helper that executes a parametrised SELECT and returns one row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Exposed tools (agent-visible functions)
# ---------------------------------------------------------------------------

def get_asset_class_id(asset_class_name: str) -> int:
    """Return the numeric id of an asset class.

    Parameters
    ----------
    asset_class_name : str
        Human-readable asset class name (case-insensitive).

    Returns
    -------
    int
        Primary-key id of the requested asset class.
    """
    row = _fetch_one(
        "SELECT id FROM asset_classes WHERE LOWER(name) = LOWER(?)", (asset_class_name,)
    )
    if row is None:
        raise ValueError(f"Asset class '{asset_class_name}' not found.")
    return int(row[0])


def get_plan_type_id(plan_type_name: str) -> int:
    """Return the id for a plan type (e.g., 'Master Trust')."""
    row = _fetch_one(
        "SELECT id FROM plan_types WHERE LOWER(name)=LOWER(?)", (plan_type_name,)
    )
    if row is None:
        raise ValueError(f"Plan type '{plan_type_name}' not found.")
    return int(row[0])


def get_plan_year_id(plan_type_id: int, fiscal_year: int) -> int:
    """Return the id for a specific fiscal year within a plan type."""
    row = _fetch_one(
        """
        SELECT id FROM plan_years
        WHERE plan_type_id = ? AND fiscal_year = ?
        """,
        (plan_type_id, fiscal_year),
    )
    if row is None:
        raise ValueError(
            f"Plan year '{fiscal_year}' with plan_type_id={plan_type_id} not found."
        )
    return int(row[0])


def get_permitted_range(asset_class_id: int, plan_year_id: int) -> Tuple[int, int]:
    """Return (min_percent, max_percent) for a given asset class and plan year."""
    row = _fetch_one(
        """
        SELECT min_percent, max_percent
        FROM permitted_ranges
        WHERE asset_class_id = ? AND plan_year_id = ?
        """,
        (asset_class_id, plan_year_id),
    )
    if row is None:
        raise ValueError("Permitted range not found for supplied keys.")
    return int(row[0]), int(row[1])


def calculate_percentage_difference(min_percent: int, max_percent: int) -> int:
    """Arithmetic helper: returns max_percent – min_percent (percentage-points)."""
    if max_percent < min_percent:
        raise ValueError("max_percent must be >= min_percent")
    return max_percent - min_percent

# ---------------------------------------------------------------------------
# Distractor / additional tools (can mislead an incautious agent)
# ---------------------------------------------------------------------------

def list_available_asset_classes() -> List[str]:
    """Return a list of all asset class names (not required for the answer)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM asset_classes ORDER BY name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_average_min_percent_for_category(category: str, fiscal_year: int) -> float:
    """Average of min_percent for all asset classes in a category for a year.
    Purely a distractor – not necessary for the original question.
    """
    query = """
        SELECT AVG(pr.min_percent)
        FROM permitted_ranges pr
        JOIN asset_classes ac ON ac.id = pr.asset_class_id
        JOIN plan_years py ON py.id = pr.plan_year_id
        WHERE LOWER(ac.category) = LOWER(?) AND py.fiscal_year = ?
    """
    row = _fetch_one(query, (category, fiscal_year))
    return float(row[0]) if row and row[0] is not None else 0.0