import sqlite3
from typing import List, Tuple
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ------------------- Internal helper -------------------

def _get_connection():
    """Return a connection to the synthetic finance SQLite database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database file at {DB_PATH}. Run synthetic_db_generator.py first."
        )
    return sqlite3.connect(DB_PATH)

# ----------------------- Tools -------------------------

def list_available_benefit_plans() -> List[str]:
    """
    Return a list with the names of all employee benefit plans that have
    contribution-expense data in the database.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT plan_name
            FROM plan_contribution_expense
            ORDER BY plan_name;
            """
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()

def get_years_with_expense_records(plan_name: str) -> List[int]:
    """
    Given the name of a benefit plan, return the fiscal years for which
    contribution-expense figures are available, sorted ascending.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fiscal_year
            FROM plan_contribution_expense
            WHERE plan_name = ?
            ORDER BY fiscal_year;
            """,
            (plan_name,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()

def get_plan_expense_for_year(plan_name: str, year: int) -> float:
    """
    Retrieve the contribution expense (in millions of dollars) for the given
    benefit plan and fiscal year. Raises ValueError if no record exists.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT expense_millions
            FROM plan_contribution_expense
            WHERE plan_name = ? AND fiscal_year = ?;
            """,
            (plan_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No contribution-expense record found for plan '{plan_name}' in {year}."
            )
        return float(row[0])
    finally:
        conn.close()

def describe_benefit_plan(plan_name: str) -> str:
    """
    Return a brief textual description of the benefit plan.
    This is a stub that could be expanded; for now it simply echoes the name.
    """
    return f"Contribution expense data for benefit plan '{plan_name}'."