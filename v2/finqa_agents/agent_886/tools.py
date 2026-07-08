import sqlite3
import os
from typing import List

# Default location of the finance DB.  The evaluator can override this with the
# FINANCE_DB_PATH environment variable if desired.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

###############################################################################
# Helper (internal) utilities – *not* intended to be called by the agent
###############################################################################

def _get_connection():
    """Return a context-managed connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)

###############################################################################
# Public tools – the agent will see the docstrings below and can invoke them.
###############################################################################

def list_available_capex_years() -> List[int]:
    """Return a sorted list of years for which capital expenditure data exists."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT year FROM capital_expenditures ORDER BY year ASC;")
        rows = cursor.fetchall()
        return [row[0] for row in rows]


def get_capex_amount(year: int) -> int:
    """Return the capital expenditures for a given year (in millions)."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT amount_million FROM capital_expenditures WHERE year = ?;",
            (year,),
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"No capital expenditure data found for year {year}.")
        return row[0]

