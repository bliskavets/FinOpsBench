import os
import sqlite3
from typing import List

_DB_PATH = os.getenv("SYN_FIN_DB_PATH", "synthetic_finance.db")

# --------------------  Internal helpers  --------------------

def _ensure_db_exists():
    if not os.path.isfile(_DB_PATH):
        raise FileNotFoundError(
            f"Database file not found at {_DB_PATH}. Run synthetic_db_generator_augmented.py first."
        )


def _fetch_one(sql: str, params: tuple):
    _ensure_db_exists()
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No result returned for the given parameters")
        return row[0]
    finally:
        conn.close()


# --------------------  Public tools  --------------------

def list_all_plans() -> List[str]:
    """
    Return the full list of benefit plan names contained in the database.
    Example usage:
        >> list_all_plans()
        ["qualified defined benefit pension plans", "401(k) employee savings plan", ...]
    """
    _ensure_db_exists()
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM Plan ORDER BY name")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def find_plan_id(plan_name: str) -> int:
    """Return the numeric ID of the plan with the given name."""
    return int(_fetch_one("SELECT id FROM Plan WHERE name = ?", (plan_name,)))


def list_periods_for_plan(plan_id: int) -> List[str]:
    """
    Given a plan_id, list the period *labels* (e.g. "2019", "2024-2028")
    for which payment information exists.
    """
    _ensure_db_exists()
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT Period.label
            FROM Payment
            JOIN Period ON Period.id = Payment.period_id
            WHERE Payment.plan_id = ?
            ORDER BY Period.start_year
            """,
            (plan_id,),
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_period_id(period_label: str) -> int:
    """Return the numeric ID of the period with the given label."""
    return int(_fetch_one("SELECT id FROM Period WHERE label = ?", (period_label,)))


def get_payment_amount(plan_id: int, period_id: int) -> float:
    """Return the payment amount (in millions USD) for the given (plan, period) IDs."""
    return float(
        _fetch_one(
            "SELECT amount_mn FROM Payment WHERE plan_id = ? AND period_id = ?",
            (plan_id, period_id),
        )
    )


def calculate_ratio(numerator: float, denominator: float, round_to: int = 2) -> float:
    """Calculate `numerator / denominator`, rounded to the specified decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute ratio.")
    return round(numerator / denominator, round_to)


# --------------------  Distraction / supplementary tools  --------------------

def usd_to_eur(amount_usd: float, year: int) -> float:
    """
    Convert a USD amount into EUR using the stored average yearly FX rate.
    This tool is NOT required to answer the main question but may look useful.
    """
    rate = float(_fetch_one("SELECT usd_to_eur FROM ExchangeRate WHERE year = ?", (year,)))
    return round(amount_usd * rate, 2)
