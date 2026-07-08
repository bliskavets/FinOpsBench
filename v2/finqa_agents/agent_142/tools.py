import sqlite3
import os
from typing import List

_DB_PATH = os.getenv("SYN_FIN_DB_PATH", "synthetic_finance.db")

# -------------------------  Low-level helper -------------------------

def _query_single_value(sql: str, params: tuple):
    """Internal helper to execute a SELECT that returns a single numeric value."""
    if not os.path.isfile(_DB_PATH):
        raise FileNotFoundError(f"Database file not found at {_DB_PATH}. Make sure synthetic_db_generator.py was executed.")
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for the given query parameters")
        return float(row[0])
    finally:
        conn.close()

# -------------------------  Public tools -------------------------

def list_available_periods_for_plan(plan_name: str) -> List[str]:
    """
    Return the list of periods (e.g. "2019", "2024-2028", etc.) for which
    benefit payment amounts are stored for a given pension/benefit plan name.
    """
    sql = "SELECT DISTINCT period FROM BenefitPayments WHERE plan_name = ? ORDER BY period"
    if not os.path.isfile(_DB_PATH):
        raise FileNotFoundError("synthetic_finance.db not found. Run the DB generator first.")
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, (plan_name,))
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_payment_amount(plan_name: str, period: str) -> float:
    """
    Given a plan name and period (year or multi-year aggregate), return the benefit
    payment amount (in millions of USD) for that combination.
    """
    sql = "SELECT amount FROM BenefitPayments WHERE plan_name = ? AND period = ?"
    return _query_single_value(sql, (plan_name, period))


def calculate_ratio(numerator: float, denominator: float, round_to: int = 2) -> float:
    """
    Compute the ratio `numerator / denominator` and round the result to the
    desired number of decimal places (default 2).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute ratio.")
    return round(numerator / denominator, round_to)
