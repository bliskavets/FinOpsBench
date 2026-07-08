import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def get_available_rate_years() -> List[int]:
    """
   Return a list of all years for which a weighted average risk-free interest
    rate is available in the database. The list is not guaranteed to be
    ordered – callers should sort if ordering is required.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM weighted_avg_risk_free_rates;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_weighted_avg_risk_free_rate(year: int) -> float:
    """
   Retrieve the weighted average risk-free interest rate for the provided
    fiscal year. The rate is returned as a percentage (e.g., 2.58 for 2.58%).
    If no data exists for the requested year, a ValueError is raised.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT rate_percent FROM weighted_avg_risk_free_rates WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No weighted average risk-free interest rate found for year {year}.")
    return row[0]


# Optional: define a mapping for agent libraries that expect a .description attribute.
get_available_rate_years.description = (
    "List all fiscal years that have a recorded weighted average risk-free interest rate."
)
get_weighted_avg_risk_free_rate.description = (
    "Get the weighted average risk-free interest rate (percentage form) for a given year."
)

__all__ = [
    "get_available_rate_years",
    "get_weighted_avg_risk_free_rate",
]
