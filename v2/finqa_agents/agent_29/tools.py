import os
import sqlite3
from typing import List

"""
Toolbox for querying synthetic_finance.db and carrying out simple computations
needed to answer questions about the dilutive effect of securities.
All functions are deliberately kept small and composable so that an agent has to
chain several of them together to obtain the final answer (multi-hop reasoning).
"""

# Path to the SQLite database. An agent (or evaluation harness) may override
# this with the environment variable `FINANCE_DB_PATH` if the DB is located
# somewhere else.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper: execute a SELECT query and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

def get_dilutive_effect(year: int) -> float:
    """Return the effect (in millions) of dilutive securities for a single year."""
    rows = _run_query(
        "SELECT effect FROM dilutive_effects WHERE year = ?", (year,)
    )
    if not rows:
        raise ValueError(f"No data for year {year}")
    return rows[0][0]

def list_dilutive_effects(start_year: int, end_year: int) -> List[float]:
    """Return a list of effects for every year in the inclusive range [start_year, end_year]."""
    rows = _run_query(
        "SELECT year, effect FROM dilutive_effects WHERE year BETWEEN ? AND ? ORDER BY year",
        (start_year, end_year),
    )
    # Ensure that we have a contiguous set of years; helps agents see missing data
    expected_years = list(range(start_year, end_year + 1))
    if len(rows) != len(expected_years):
        missing = set(expected_years) - {y for y, _ in rows}
        raise ValueError(f"Missing data for years: {sorted(missing)}")
    return [effect for _, effect in rows]

def compute_average(values: List[float]) -> float:
    """Compute the arithmetic mean of a list of floats."""
    if not values:
        raise ValueError("Cannot compute average of empty list")
    return sum(values) / len(values)

def truncate_to_two_decimals(value: float) -> float:
    """Truncate (not round) a float to two decimal places."""
    return int(value * 100) / 100.0

__all__ = [
    "get_dilutive_effect",
    "list_dilutive_effects",
    "compute_average",
    "truncate_to_two_decimals",
]