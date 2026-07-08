import sqlite3
from typing import List, Dict
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

############################################################
# Helper utilities (kept private – not exposed as tools)   #
############################################################

def _open_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Make sure synthetic_db_generator.py has been executed."
        )
    return sqlite3.connect(str(DB_PATH))

################################################################################
# Public tool functions – these are the only call-points visible to the agent. #
################################################################################

def list_years_with_option_data() -> List[int]:
    """Return a sorted list of calendar years for which option information is stored."""
    conn = _open_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM options_data ORDER BY year ASC;")
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def get_option_metrics(year: int) -> Dict[str, float]:
    """Return key metrics for a given year.

    Output example:
        {
            "exercisable_shares": 10743000,
            "weighted_avg_price": 58.38
        }
    """
    conn = _open_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT exercisable_shares, weighted_avg_price FROM options_data WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data available for year {year}.")
        return {
            "exercisable_shares": row[0],
            "weighted_avg_price": row[1],
        }
    finally:
        conn.close()


def calculate_average(values: List[float]) -> float:
    """Return the arithmetic mean of a list of numeric values rounded to two decimals."""
    if not values:
        raise ValueError("Input list is empty – cannot compute average.")
    return round(sum(values) / len(values), 2)

################################################################################
# Extra / distractor tool (not strictly required for the correct answer):     #
################################################################################

def get_total_exercisable_shares(years: List[int]) -> int:
    """Return the total number of exercisable option shares for the specified years."""
    if not years:
        raise ValueError("'years' list cannot be empty.")
    conn = _open_connection()
    try:
        placeholder = ",".join("?" * len(years))
        query = f"SELECT SUM(exercisable_shares) FROM options_data WHERE year IN ({placeholder});"
        cur = conn.cursor()
        cur.execute(query, tuple(years))
        result = cur.fetchone()[0]
        if result is None:
            raise ValueError("No matching years found in the database for the provided list.")
        return int(result)
    finally:
        conn.close()