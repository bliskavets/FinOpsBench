import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _connect(db_path: str = DB_PATH):
    """Internal helper to create a read-only connection to the SQLite database."""
    return sqlite3.connect(db_path)


def list_available_financial_metrics(db_path: str = DB_PATH) -> List[str]:
    """
    Return a list of all distinct financial metric names stored in the database.

    Example use-case: discover what metrics are present (e.g. "total operating revenues").
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT metric FROM financial_metrics ORDER BY metric;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_metric_amount_for_year(metric: str, year: int, db_path: str = DB_PATH) -> int:
    """
    Given a metric name (case-insensitive) and a year, return the numeric amount.

    Raises ValueError if the (metric, year) pair is not found.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM financial_metrics WHERE lower(metric)=lower(?) AND year=?;",
            (metric, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry for metric '{metric}' in {year} found in DB.")
        return row[0]


def calculate_percentage_growth(previous_amount: int, current_amount: int) -> str:
    """
    Given two amounts (previous then current), return the growth rate expressed as a
    whole-number percentage string like "109%".
    The function computes (current/previous)*100 rounded to the nearest integer.
    """
    if previous_amount == 0:
        raise ValueError("Previous amount cannot be zero when calculating growth rate.")
    pct = round((current_amount / previous_amount) * 100)
    return f"{pct}%"