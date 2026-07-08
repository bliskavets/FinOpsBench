import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# Tools for querying the synthetic finance database.
# ---------------------------------------------------------------------------
# These helpers deliberately expose only high-level, well-described
# functionality instead of arbitrary SQL access.  An agent must chain the
# tools to ultimately compute the requested figure.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default location used by the generator


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Internal helper to run a SELECT that returns a single integer value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_units_by_category(category: str) -> Optional[int]:
    """Return the apartment *units* count for the given ownership category.

    Accepted values (case-insensitive) include "consolidated",
    "unconsolidated", and "total".  If the category is not found the tool
    returns None.
    """
    return _fetch_single_value(
        "SELECT units FROM multifamily_units WHERE lower(category)=lower(?)",
        (category,),
    )


def calculate_percentage(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Compute *numerator / denominator* as a percentage string rounded to the
    specified number of *decimals* places.  The result is returned in the form
    "XX.XX%".  A ValueError is raised if *denominator* is zero.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when calculating percentage")
    pct = numerator * 100.0 / denominator
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)
