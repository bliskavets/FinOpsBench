"""Tools for querying diversification benefit data and performing computations.
These tools will be available for the agent.  Each tool is intentionally narrow so
that an agent needs to compose several of them to reach the final answer.
"""

import os
import sqlite3
from typing import List, Union

# Default database location (will be produced by synthetic_db_generator.py)
DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FIN_DB", "synthetic_finance.db")

###############################################################################
# Internal helpers (NOT exposed as tools – they are used by the tool wrappers)
###############################################################################

def _get_connection(db_path: str = DEFAULT_DB_PATH):
    """Return a read-only connection to the SQLite database."""
    # Opening in read-only mode to make sure tools cannot mutate the DB.
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_single_value(query: str, params: tuple) -> Union[int, float]:
    """Utility to run a query that returns exactly one numeric cell."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned from the database for the given parameters.")
        return row[0]

###############################################################################
# Exposed tools
###############################################################################

def list_years_with_diversification_benefit() -> List[int]:
    """Return a sorted list of all years for which diversification benefit data exists."""
    query = "SELECT year FROM diversification_benefit ORDER BY year;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        return [row[0] for row in rows]


def get_average_diversification_benefit(year: int) -> float:
    """Return the average IB & Other VaR diversification benefit (in millions) for the given year."""
    query = "SELECT average_benefit_million FROM diversification_benefit WHERE year = ?;"
    return _fetch_single_value(query, (year,))


def compute_difference(current_year_value: float, previous_year_value: float) -> float:
    """Compute the arithmetic difference between two yearly values.

    A positive result means the value increased, while a negative result
    indicates a decrease.
    """
    return current_year_value - previous_year_value


def round_to_int(value: float) -> int:
    """Round a floating-point number to the nearest integer.

    This tool is handy because the final answer is expected to be an integer
    expressed in millions of USD.
    """
    return int(round(value))

###############################################################################
# Mapping for the agent framework (smol-agents expects a list of callables)
###############################################################################

ALL_TOOLS = [
    list_years_with_diversification_benefit,
    get_average_diversification_benefit,
    compute_difference,
    round_to_int,
]
