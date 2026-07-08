import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def _fetch_amount(year: int, category: str) -> int:
    """Internal helper. Retrieves the amount (in thousands USD) for a given
    category and year from the capital_expenditures table."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM capital_expenditures
            WHERE year = ? AND LOWER(category) = LOWER(?)
            """,
            (year, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No record for category '{category}' in {year}.")
        return row[0]
    finally:
        conn.close()


def get_leasing_costs_amount(year: int) -> int:
    """Return the absolute amount (in thousands USD) of capital expenditures
    classified as "leasing costs" for the specified year."""
    return _fetch_amount(year, "leasing costs")


def get_total_capital_expenditures(year: int) -> int:
    """Return the total capital expenditures (in thousands USD) for the specified
    year.  The number corresponds to the row labelled "totals" in the table.
    """
    return _fetch_amount(year, "totals")
