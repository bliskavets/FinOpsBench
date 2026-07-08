import sqlite3
from typing import List, Tuple

"""tools_augmented.py

A richer toolset that works on the *augmented* synthetic_finance.db.
These abstractions are intentionally more granular so that an agent
usually needs to chain several of them to obtain the final answer.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper: internal DB connector (not exposed as a tool on purpose)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a read-only SELECT query and return all rows (as tuples)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools – every function below is a *tool* that the agent can call.
# ---------------------------------------------------------------------------

def list_all_intangible_categories() -> List[str]:
    """Return a list with the names of all available intangible-asset categories."""
    rows = _query_db("SELECT name FROM categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Given a category name, return its unique internal identifier.

    This is useful because most other tables reference the *id* rather than
    the name directly.
    """
    rows = _query_db(
        "SELECT id FROM categories WHERE lower(name)=lower(?);", (category_name,)
    )
    if not rows:
        raise ValueError(f"Category '{category_name}' not found in database")
    return int(rows[0][0])


def list_fiscal_years_for_category(category_name: str) -> List[int]:
    """Return all fiscal years for which lifecycle statistics exist for a category."""
    cat_id = get_category_id(category_name)
    rows = _query_db(
        """
        SELECT DISTINCT fiscal_year
        FROM lifecycle_statistics
        WHERE category_id=?
        ORDER BY fiscal_year ASC;
        """,
        (cat_id,),
    )
    return [int(r[0]) for r in rows]


def get_latest_fiscal_year_for_category(category_name: str) -> int:
    """Return the most recent fiscal year available for a given category."""
    years = list_fiscal_years_for_category(category_name)
    if not years:
        raise ValueError(
            f"No lifecycle statistics found for category '{category_name}'"
        )
    return max(years)


def get_weighted_average_useful_life_for_category_and_year(
    category_name: str, fiscal_year: int
) -> float:
    """Return the weighted-average useful life for a category in a given year."""
    cat_id = get_category_id(category_name)
    rows = _query_db(
        """
        SELECT weighted_average_useful_life
        FROM lifecycle_statistics
        WHERE category_id=? AND fiscal_year=?;
        """,
        (cat_id, fiscal_year),
    )
    if not rows:
        raise ValueError(
            f"No record for category '{category_name}' in fiscal year {fiscal_year}"
        )
    return float(rows[0][0])


def compute_average(values: List[float]) -> float:
    """Compute the arithmetic mean of a non-empty list of numbers."""
    if not values:
        raise ValueError("Cannot compute the average of an empty list")
    return sum(values) / len(values)

# ---------------------------------------------------------------------------
# Decoy / distracting tools (not needed for the correct plan, but plausible)
# ---------------------------------------------------------------------------

def get_full_lifecycle_for_category(category_name: str) -> List[Tuple[int, float]]:
    """Return (year, weighted_average_useful_life) tuples for all years of a category.

    This tool provides *all* historical values. It can be useful but requires the
    agent to know that only the newest year should be considered for the
    question at hand, which increases the reasoning depth.
    """
    cat_id = get_category_id(category_name)
    rows = _query_db(
        """
        SELECT fiscal_year, weighted_average_useful_life
        FROM lifecycle_statistics
        WHERE category_id=?
        ORDER BY fiscal_year ASC;
        """,
        (cat_id,),
    )
    return [(int(year), float(life)) for year, life in rows]


def get_number_of_categories() -> int:
    """Return how many distinct intangible-asset categories exist in the database."""
    rows = _query_db("SELECT COUNT(*) FROM categories;")
    return int(rows[0][0])
