import sqlite3
from typing import List
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Utility – internal use only (NOT exposed as a tool)
# -----------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()):  # noqa: D401
    """Run a SELECT that is expected to return a single row / single column."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no data. Params were: %s" % (params,))
        return row[0]
    finally:
        con.close()


# -----------------------------------------------------------------------------
# Public tools available to the agent
# -----------------------------------------------------------------------------

def list_available_severance_years() -> List[int]:
    """Return a list of fiscal years for which severance-liability data exists."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
        cur.execute("SELECT year FROM severance_liabilities ORDER BY year;")
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        con.close()


def get_severance_liability(year: int) -> int:
    """Return the accrued severance liability (in USD) for the given fiscal year."""
    return int(_fetch_one(
        "SELECT liability_usd FROM severance_liabilities WHERE year = ?;",
        (year,),
    ))


def calculate_ratio(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Return the ratio numerator/denominator rounded to the given decimal places as a string."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a ratio.")
    ratio = numerator / denominator
    return f"{ratio:.{decimals}f}"


# -----------------------------------------------------------------------------
# Distractor / supplementary tools (not strictly needed to answer the question)
# -----------------------------------------------------------------------------

def get_average_liability(start_year: int, end_year: int) -> float:
    """Return the average liability between *inclusive* start and end years."""
    if start_year > end_year:
        start_year, end_year = end_year, start_year
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
        cur.execute(
            "SELECT AVG(liability_usd) FROM severance_liabilities WHERE year BETWEEN ? AND ?;",
            (start_year, end_year),
        )
        avg_val = cur.fetchone()[0]
        if avg_val is None:
            raise ValueError("No rows in requested range.")
        return float(avg_val)
    finally:
        con.close()