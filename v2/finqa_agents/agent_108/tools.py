import os
import sqlite3
from typing import List

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# Helper to ensure we always open the DB in read-only mode (safety)
def _get_connection():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Make sure synthetic_db_generator.py has been executed."
        )
    # URI format to open read-only
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def list_plan_categories() -> List[str]:
    """
    Return a list of all distinct plan categories present in the equity_compensation_plans table.
    Example output: ["approved", "not_approved"].
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT plan_category FROM equity_compensation_plans;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def fetch_outstanding_securities(plan_category: str) -> int:
    """
    Given a plan category (e.g. "approved"), return the number of securities that
    have already been issued / are outstanding for that category.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT outstanding_securities
            FROM equity_compensation_plans
            WHERE plan_category = ?;
            """,
            (plan_category,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown plan category: {plan_category}")
    return int(row[0])


def fetch_remaining_authorized_securities(plan_category: str) -> int:
    """
    Given a plan category, return the number of securities that are *authorized but
    not yet issued* (i.e. remaining) for that category.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT remaining_securities
            FROM equity_compensation_plans
            WHERE plan_category = ?;
            """,
            (plan_category,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown plan category: {plan_category}")
    return int(row[0])


def compute_total_authorized(plan_category: str) -> int:
    """
    Convenience tool: returns the total number of securities authorised for the
    given category (outstanding + remaining). This can save an extra arithmetic
    step but is *not* strictly required to solve the task – agents may opt to
    call the other two primitive tools instead.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT outstanding_securities + remaining_securities AS total
            FROM equity_compensation_plans
            WHERE plan_category = ?;
            """,
            (plan_category,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown plan category: {plan_category}")
    return int(row[0])