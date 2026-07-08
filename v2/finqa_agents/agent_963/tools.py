import os
import sqlite3
from typing import List, Optional, Union

_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_conn():
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Make sure the synthetic_db_generator.py has been run first."
        )
    return sqlite3.connect(_DB_PATH)


def get_long_term_debt_years() -> List[str]:
    """Return a list of all year labels that have scheduled long-term debt maturity amounts.

    Example output: ["2019", "2020", "2021", "2022", "2023", "2024 and thereafter"]
    """
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT year_label FROM long_term_debt_maturity ORDER BY id;")
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def get_maturity_amount(year_label: str) -> Optional[int]:
    """Retrieve the scheduled maturity amount (in thousands) for the specified year label.

    If the year label is not found, returns None.
    """
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_thousands FROM long_term_debt_maturity WHERE year_label = ?;",
            (year_label,),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_total_long_term_debt() -> int:
    """Return the total reported long-term debt across all maturity years (in thousands)."""
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT SUM(amount_thousands) FROM long_term_debt_maturity;")
        (total,) = cur.fetchone()
        return int(total)
    finally:
        conn.close()
