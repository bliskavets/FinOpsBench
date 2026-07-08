"""Tools for retrieving sponsorship payment data from the synthetic finance database.
All functions are simple wrappers around SQL queries so agents do not need to know SQL.
Each tool returns Python primitives (int, str, list) that can be used in further reasoning
steps.
"""

import sqlite3
from pathlib import Path
from typing import List, Dict, Union

# Default location of the database that the synthetic_db_generator.py creates.
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal) : execute a read-only query
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Executes a SELECT query against the database and returns all rows."""
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# PUBLIC TOOLS ­– these are the functions the agent will be able to call.
# ---------------------------------------------------------------------------

def get_all_sponsorship_payment_periods() -> List[str]:
    """
    Return a list of period labels for which the company has minimum sponsorship
    and other marketing payment obligations.

    Example return value:
        ["2017", "2018", "2019", "2020", "2021", "2022 and thereafter"]
    """
    rows = _fetchall(
        """
        SELECT period_label
        FROM sponsorship_minimum_payments
        WHERE period_label NOT LIKE 'total%'
        ORDER BY id
        """
    )
    return [r[0] for r in rows]


def get_sponsorship_payment_amount_for_period(period_label: str) -> int:
    """
    Given a period label (e.g., "2017"), return the contractual minimum amount
    (in thousands of USD) to be paid during that period under sponsorship and
    marketing agreements.

    If the period is not found, the function raises a ValueError.
    """
    rows = _fetchall(
        """
        SELECT amount
        FROM sponsorship_minimum_payments
        WHERE period_label = ?
        """,
        (period_label,),
    )
    if not rows:
        raise ValueError(f"Period label '{period_label}' not found in database.")
    return rows[0][0]


def get_total_future_minimum_sponsorship_payments() -> int:
    """
    Return the total of all future minimum sponsorship and other marketing
    payment obligations (in thousands of USD).
    """
    rows = _fetchall(
        """
        SELECT amount
        FROM sponsorship_minimum_payments
        WHERE period_label LIKE 'total future minimum sponsorship%'
        """
    )
    if not rows:
        raise RuntimeError("Total future minimum sponsorship payments not found in database.")
    return rows[0][0]
