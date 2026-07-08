import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper (internal) – open a read-only connection -------------------------------------------------
# ---------------------------------------------------------------------------

def _connect():
    """Return a NEW sqlite3 connection to the synthetic finance database.

    The function purposefully keeps the database path internal so the agent
    cannot obtain it directly – interaction must happen through the declared
    tools below.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic finance database not found. Make sure synthetic_db_generator.py has been executed."
        )
    # `check_same_thread=False` allows subsequent tool calls reusing objects if
    # needed, but every tool opens its own short-lived connection anyway.
    return sqlite3.connect(DB_PATH, check_same_thread=False)

# ---------------------------------------------------------------------------
# Public tools ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_space_systems_years(start_year: int, end_year: int) -> List[int]:
    """Return a sorted list of distinct financial years (inclusive) that fall
    within [start_year, end_year] for which Space Systems financial records
    exist in the database.

    Example: list_space_systems_years(2014, 2016) -> [2014, 2015, 2016]
    """
    if start_year > end_year:
        raise ValueError("start_year must not be after end_year")

    query = """
        SELECT year FROM space_systems_financials
        WHERE year BETWEEN ? AND ?
        ORDER BY year
    """
    with _connect() as conn:
        rows = conn.execute(query, (start_year, end_year)).fetchall()
    return [row[0] for row in rows]

def get_space_systems_operating_profit(year: int) -> float:
    """Return the operating profit (in millions) for Space Systems for the given year.

    If the year is not found, the function raises a ValueError.
    """
    query = "SELECT operating_profit FROM space_systems_financials WHERE year = ?"
    with _connect() as conn:
        row = conn.execute(query, (year,)).fetchone()
    if row is None:
        raise ValueError(f"No operating profit data available for year {year}.")
    return row[0]
