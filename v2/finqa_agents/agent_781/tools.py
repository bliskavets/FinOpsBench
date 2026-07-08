"""tools.py

A small, human-readable toolkit that provides controlled access to the
SQLite database produced by `synthetic_db_generator.py`.

Only high-level abstractions are exposed – direct SQL execution is NOT
possible for an agent.  Each tool is documented with an easy to
understand description of what it returns and what parameters it
expects.

The question we ultimately want to solve is:
    "What is the average berths capacity on Mein Schiff 1 and Mein Schiff 2?"

The tools are deliberately designed so that the answer can be obtained
in more than one hop.

Tool categories the agent may find useful:
  • Cruise-line level data (aggregate capacity, number of ships, etc.)
  • Ship-level data (list of ships for a cruise line, individual
    capacity of a ship)

All numeric values are returned as Python `int`s for easy downstream
calculations.
"""

from typing import List, Tuple, Optional
import sqlite3
import os

# Default location of the SQLite database.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – NOT exposed to the agent
# ---------------------------------------------------------------------------

def _query_single_value(query: str, params: Tuple = ()) -> Optional[int]:
    """Execute a query expected to return a single scalar value (first column).
    Returns `None` if the query has no results.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def _query_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a query and return all rows as list of tuples."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools – these **are** exposed to the agent
# ---------------------------------------------------------------------------


def get_cruise_line_basic_stats(line_name: str) -> Tuple[int, int]:
    """Return (aggregate_capacity, ship_count) for the given cruise line.

    Parameters
    ----------
    line_name : str
        The official name of the cruise line (e.g. "TUI Cruises").

    Returns
    -------
    tuple
        (aggregate_capacity, ship_count) – both integers.  Returns
        (0, 0) if the cruise line is not found.
    """
    aggregate = _query_single_value(
        "SELECT aggregate_capacity FROM cruise_lines WHERE name = ?", (line_name,)
    )
    count = _query_single_value(
        "SELECT ship_count FROM cruise_lines WHERE name = ?", (line_name,)
    )
    if aggregate is None or count is None:
        return (0, 0)
    return (aggregate, count)


def list_ships_for_cruise_line(line_name: str) -> List[str]:
    """Return a list with the names of all ships operated by the cruise line.

    This can be useful when the agent decides to drill down to ship-level
    information instead of using aggregate figures.
    """
    rows = _query_all(
        """
        SELECT s.name
        FROM ships AS s
        JOIN cruise_lines AS c ON s.cruise_line_id = c.id
        WHERE c.name = ?
        ORDER BY s.name
        """,
        (line_name,),
    )
    return [r[0] for r in rows]


def get_ship_capacity(ship_name: str) -> int:
    """Return the berth capacity for a single ship.

    If the ship is not found, the function returns 0.
    """
    cap = _query_single_value(
        "SELECT capacity FROM ships WHERE name = ?", (ship_name,)
    )
    return cap or 0

# A list of callables that the agent framework can inspect automatically
__all__ = [
    "get_cruise_line_basic_stats",
    "list_ships_for_cruise_line",
    "get_ship_capacity",
]