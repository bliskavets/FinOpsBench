import sqlite3
from typing import List, Optional

"""
A lightweight toolbox exposing just enough functionality for an agent to answer
questions about cumulative total returns that are stored in the synthetic
SQLite database generated at the previous step (synthetic_finance.db).

Each tool is a thin wrapper around a parameterised SQL query – direct SQL
access is **not** exposed to the agent so that it has to invoke the appropriate
abstractions in multiple hops to reach the final answer.
"""

_DB_PATH = "synthetic_finance.db"


def _run_query(query: str, params: Optional[tuple] = None):
    """Internal helper – opens a connection, runs the query and returns rows."""
    params = params or ()
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools – these are the ONLY functions the external agent can call
# ---------------------------------------------------------------------------

def list_entities() -> List[str]:
    """Return a list of all distinct entity names contained in the database."""
    rows = _run_query("SELECT DISTINCT entity_name FROM cumulative_returns ORDER BY 1;")
    return [r[0] for r in rows]


def get_available_years_for_entity(entity_name: str) -> List[int]:
    """Return the years for which we have cumulative return data for the entity."""
    rows = _run_query(
        "SELECT year FROM cumulative_returns WHERE entity_name = ? ORDER BY year;",
        (entity_name,),
    )
    return [int(r[0]) for r in rows]


def get_cumulative_return(entity_name: str, year: int) -> float:
    """Return the cumulative total return for a given entity in the specified year.

    Example usage:
        >>> get_cumulative_return("S&P 500", 2014)
        205.14
    """
    rows = _run_query(
        """
        SELECT return_value FROM cumulative_returns
        WHERE entity_name = ? AND year = ?;
        """,
        (entity_name, year),
    )
    if not rows:
        raise ValueError(f"No data for entity '{entity_name}' in year {year}.")
    return float(rows[0][0])


# A registry mapping tool names to callables so the agent infrastructure can
# automatically pick them up (useful later when we plug into smol-agents).
TOOLS = {
    "list_entities": list_entities,
    "get_available_years_for_entity": get_available_years_for_entity,
    "get_cumulative_return": get_cumulative_return,
}
