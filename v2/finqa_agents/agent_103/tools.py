import os
import sqlite3
from typing import List, Union

# ---------------------------------------------------------------------------
# Indirect helper to locate the database file.  In the evaluation framework,
# an environment variable `SYNTHETIC_DB_PATH` will point at the freshly
# generated SQLite file.  We fall back to the default name that the generator
# writes when the variable is absent so that the tooling is still runnable in
# isolation.
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# NOTE:  All tools purposefully expose very small, well-scoped pieces of logic
# in order to force an agent to compose several calls before it can derive the
# final answer.  No single tool reveals the percentage directly.
# ---------------------------------------------------------------------------

def _run_single_value_query(sql: str, params: tuple) -> Union[int, float]:
    """Internal helper that executes a parameterised query expected to return
    exactly one numeric cell.  It intentionally keeps the DB interaction
    encapsulated so agents cannot perform arbitrary queries.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned from query – check parameters")
    return row[0]

# ---------------------------------------------------------------------------
# Tool definitions – the names & docstrings will be surfaced to the agent.
# ---------------------------------------------------------------------------

def list_available_property_categories() -> List[str]:
    """Return a list of textual categories for which the company tracks
    property square-foot information (e.g., owned, leased, total)."""
    sql = "SELECT category FROM property_space ORDER BY category;"
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql)
    categories = [r[0] for r in cur.fetchall()]
    conn.close()
    return categories


def get_category_square_feet(category: str, region: str) -> float:
    """Retrieve the amount of square feet (in thousands) for a given category
    and region.

    Parameters
    ----------
    category : str
        One value from `list_available_property_categories()` (case insensitive).
    region : str
        Must be one of: 'united_states', 'other_countries', 'total'.

    Returns
    -------
    float
        Square feet in thousands for the requested slice.
    """
    region_column_map = {
        "united_states": "united_states",
        "other_countries": "other_countries",
        "total": "total",
    }
    region_key = region.lower()
    if region_key not in region_column_map:
        raise ValueError("Unsupported region – choose from: united_states, other_countries, total")

    col = region_column_map[region_key]
    sql = f"SELECT {col} FROM property_space WHERE LOWER(category) = LOWER(?)"  # nosec B608
    sq_ft = _run_single_value_query(sql, (category,))
    return float(sq_ft)


def compute_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Utility that converts a numerator & denominator into a percentage
    string rounded to the requested number of decimal places.  This gives the
    agent a way to perform the final arithmetic step without resorting to its
    own calculator capabilities (encouraging orderly tool usage).
    """
    if whole == 0:
        raise ValueError("Denominator cannot be zero when computing percentage")
    pct = round(part / whole * 100, precision)
    return f"{pct}%"