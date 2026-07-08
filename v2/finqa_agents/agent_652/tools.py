"""
Step 3: tools.py
----------------
A small collection of high-level helper functions that an agent can invoke
(via function calling) to eventually compute the required answer.

Each tool is intentionally narrow in scope so that a solver must combine
several of them (multi-hop reasoning) to reach the final answer.

The tools query the SQLite database created by `synthetic_db_generator.py`.
No raw SQL access is exposed to the agent – all interaction happens through
these abstractions.
"""

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (not exposed as tools)                                     
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Any:
    """Internal helper to run a single-row SELECT and return the first column."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH.absolute()}. Have you run the "
            "synthetic_db_generator.py script?"
        )

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(query, params)
        row = cursor.fetchone()
        if row is None:
            raise ValueError("No data found for given parameters.")
        return row[0]

# ---------------------------------------------------------------------------
# Public tool functions                                                        
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of years for which diluted share data is available."""
    query = "SELECT year FROM diluted_shares ORDER BY year;"
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(query)
        return [row[0] for row in cursor.fetchall()]

def retrieve_diluted_shares(year: int) -> float:
    """Return the weighted average shares outstanding for diluted EPS in `year`.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2006).

    Returns
    -------
    float
        The diluted weighted-average share count for the requested year
        (in millions).
    """
    query = "SELECT diluted FROM diluted_shares WHERE year = ?;"
    return float(_fetch_one(query, (year,)))

def calculate_change(start_value: float, end_value: float) -> float:
    """Return the arithmetic change from `start_value` to `end_value`.

    The result is `end_value - start_value`, rounded to one decimal place.
    A negative number indicates a decline.
    """
    return round(end_value - start_value, 1)

# A registry mapping names to callables – useful for agent frameworks.
TOOLS = {
    "list_available_years": list_available_years,
    "retrieve_diluted_shares": retrieve_diluted_shares,
    "calculate_change": calculate_change,
}