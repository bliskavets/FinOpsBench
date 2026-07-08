import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator

# -----------------------------------------------------------------------------
# Helper (internal) – NOT exposed as a tool.  Opens a read-only connection.
# -----------------------------------------------------------------------------

def _connect(db_path: str = DB_PATH):
    """Open a SQLite connection in read-only mode."""
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# -----------------------------------------------------------------------------
# Public tool 1
# -----------------------------------------------------------------------------

def get_recurring_leasing_costs(year: int, db_path: str = DB_PATH) -> float:
    """
    Return the dollar amount (as float) of the "recurring leasing costs" entry
    for the specified fiscal year.
    """
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM capital_expenditures
            WHERE year = ? AND LOWER(category) = 'recurring leasing costs'
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for recurring leasing costs in {year}")
        return float(row[0])

# -----------------------------------------------------------------------------
# Public tool 2
# -----------------------------------------------------------------------------

def get_total_recurring_capital_expenditures(year: int, db_path: str = DB_PATH) -> float:
    """
    Return the *total* recurring capital expenditures (as float) for the given
    fiscal year.  This corresponds to the "totals" row in the source table.
    """
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM capital_expenditures
            WHERE year = ? AND LOWER(category) = 'totals'
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No totals entry for {year}")
        return float(row[0])

# -----------------------------------------------------------------------------
# An *extra* (distractor) tool: not required to solve the task but may attract
# an unwary agent if planning is poor.
# -----------------------------------------------------------------------------

def get_building_improvements_amount(year: int, db_path: str = DB_PATH) -> float:
    """
    Return the amount spent on building improvements for the specified year.
    This information is *not* needed to answer the primary question but is
    provided as a realistic additional capability.
    """
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM capital_expenditures
            WHERE year = ? AND LOWER(category) = 'building improvements'
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No building improvements entry for {year}")
        return float(row[0])