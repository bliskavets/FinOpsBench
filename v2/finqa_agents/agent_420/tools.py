import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

#############################
# Helper for DB connection  #
#############################

def _fetch_one(query: str, params: tuple):
    """Internal helper to run a SELECT that is expected to return one row and one column."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic finance database not found. Make sure synthetic_db_generator.py has been executed."
        )

    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError("Requested data not found in the synthetic database.")

    return row[0]

#############################
# Public agent-facing tools #
#############################


def get_operating_lease_expense(year: int) -> float:
    """Return the rental expense (in millions of USD) incurred under operating leases for a given year."""
    query = "SELECT expense FROM operating_lease_expenses WHERE year = ?;"
    return _fetch_one(query, (year,))


def get_capital_lease_gross_cost(year: int) -> float:
    """Return the gross cost (in millions of USD) of facilities funded by the company that are recognized as capital lease assets for a given year."""
    query = "SELECT gross_cost FROM capital_lease_assets WHERE year = ?;"
    return _fetch_one(query, (year,))


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Compute percentage = numerator / denominator * 100 rounded to the specified decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    return round((numerator / denominator) * 100, decimals)