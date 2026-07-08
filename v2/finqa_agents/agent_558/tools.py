"""tools.py

High-level helper functions ("tools") that an agent can invoke to obtain
information about Celanese’s Research & Development (R&D) expenses and to
perform arithmetic operations needed to answer the question.

The agent is NOT given direct SQL access.  Instead it can call the public
functions exposed below.  Internally those functions open the SQLite data base
created by `synthetic_db_generator.py` and return the requested information.

Each function contains a concise doc-string that will be shown to the agent so
that it can understand what the tool does.
"""

import sqlite3
from typing import List

# Path to the SQLite file that `synthetic_db_generator.py` creates.
DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed to the agent – they are prefixed with an
# underscore)
###############################################################################

def _query_single_value(query: str, params=()):
    """Execute a query that is expected to return a single row with a single column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for the given parameters.")
    return row[0]

###############################################################################
# PUBLIC TOOLS – these are the only functions the agent will see and can call
###############################################################################

def list_available_rd_years() -> List[int]:
    """Return a list of fiscal years for which R&D expense information exists."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM research_development_expense ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_rd_expense(year: int) -> float:
    """Return the company’s Research & Development expense for the given year (in USD millions)."""
    value = _query_single_value(
        "SELECT expense_million FROM research_development_expense WHERE year = ?;",
        (year,),
    )
    return float(value)


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from an old value to a new value.

    Example: old=119, new=78  =>  (78-119)/119*100 ≈ -34.45
    A negative result means a decrease.
    """
    if old_value == 0:
        raise ValueError("Cannot compute percentage change from a base of zero.")
    return (new_value - old_value) / old_value * 100.0

