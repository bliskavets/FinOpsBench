"""tools_augmented.py
---------------------------------------------------------------------
High-level, human-readable helper functions that expose *just enough*
information from the **augmented** synthetic finance database for an
LLM-style agent to decide whether JPMorgan Chase out-performed the
S&P 500 index.

The helpers are deliberately designed so that the shortest successful
solution requires *multiple* tool calls (≥ 2 hops) while also sprinkling
in a handful of plausible but ultimately irrelevant utilities that may
lure a weaker agent down the wrong path.
---------------------------------------------------------------------
"""
from __future__ import annotations

import sqlite3
from statistics import mean
from typing import List, Tuple

# The database file that `synthetic_db_generator_augmented.py` creates
DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed to the agent)                                 #
###############################################################################

def _fetchall(query: str, params: Tuple | tuple = ()) -> list[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple | tuple = ()) -> tuple | None:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _get_entity_id(name: str) -> int:
    row = _fetchone("SELECT id FROM entities WHERE LOWER(name) = LOWER(?);", (name,))
    if row is None:
        raise ValueError(f"Entity named '{name}' not found in the database.")
    return int(row[0])

###############################################################################
#   PUBLIC TOOLS – these are the functions that will be made available to an  #
#   autonomous agent. The docstrings are written in natural language as        #
#   guidance and will be included verbatim when the tools are registered in   #
#   `agent.py`.                                                               #
###############################################################################

def list_all_entities() -> List[str]:
    """Return the full list of entity names that exist in the database."""
    rows = _fetchall("SELECT name FROM entities ORDER BY name;")
    return [r[0] for r in rows]


def get_entity_type(entity_name: str) -> str:
    """Return the type of the given entity (e.g. 'stock' or 'index')."""
    row = _fetchone(
        "SELECT type FROM entities WHERE LOWER(name) = LOWER(?);", (entity_name,)
    )
    if row is None:
        raise ValueError(f"Entity '{entity_name}' not recognised.")
    return row[0]


def list_years_for_entity(entity_name: str) -> List[int]:
    """List every year for which cumulative-return data is available."""
    entity_id = _get_entity_id(entity_name)
    rows = _fetchall(
        "SELECT year FROM cumulative_returns WHERE entity_id = ? ORDER BY year;",
        (entity_id,),
    )
    return [int(r[0]) for r in rows]


def get_most_recent_year(entity_name: str) -> int:
    """Convenience helper that returns the *latest* year with data."""
    years = list_years_for_entity(entity_name)
    if not years:
        raise ValueError(f"No cumulative-return data for '{entity_name}'.")
    return max(years)


def get_cumulative_return(entity_name: str, year: int) -> float:
    """Fetch the cumulative total return (in dollars) for an entity and year."""
    entity_id = _get_entity_id(entity_name)
    row = _fetchone(
        """
        SELECT return_value
          FROM cumulative_returns
         WHERE entity_id = ? AND year = ?;
        """,
        (entity_id, year),
    )
    if row is None:
        raise ValueError(
            f"No cumulative-return value for '{entity_name}' in {year}.")
    return float(row[0])


def compare_two_numbers(a: float, b: float) -> str:
    """Compare two numeric values; return 'greater', 'equal' or 'less'."""
    if a > b:
        return "greater"
    if a < b:
        return "less"
    return "equal"

###############################################################################
#  Distractor / supplementary tools – realistic but NOT needed for the       #
#  correct solution. These may entice the agent to explore dead ends.        #
###############################################################################

def average_daily_price(entity_name: str, year: int) -> float:
    """Return the average closing price for an entity during the specified year.
    Only works for entities that have daily price data. If none exists,
    an informative error is raised. (This tool is *not* required to answer
    the question.)
    """
    entity_id = _get_entity_id(entity_name)
    rows = _fetchall(
        """
        SELECT close_price
          FROM daily_prices
         WHERE entity_id = ? AND strftime('%Y', date) = ?;
        """,
        (entity_id, str(year)),
    )
    if not rows:
        raise ValueError(
            f"No daily-price records for '{entity_name}' in {year}.")
    return mean(row[0] for row in rows)


def entities_by_sector(sector_name: str) -> List[str]:
    """Return all entities that belong to a given economic sector."""
    rows = _fetchall(
        """
        SELECT e.name
          FROM entities      e
          JOIN entity_sector es ON es.entity_id = e.id
          JOIN sectors       s  ON s.id        = es.sector_id
         WHERE LOWER(s.name) = LOWER(?)
         ORDER BY e.name;
        """,
        (sector_name,),
    )
    return [r[0] for r in rows]
