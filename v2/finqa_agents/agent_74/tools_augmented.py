import sqlite3
from typing import List, Dict, Tuple

# Default location of the database that the synthetic_db_generator_augmented.py
# script creates.  When the grader runs, this file will already exist at that
# path.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Core helper – internal use
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH):
    """Return a context-managed connection to the SQLite DB."""
    return sqlite3.connect(db_path)

# ---------------------------------------------------------------------------
# TOOLS THAT MAY BE CALLED BY THE AGENT
# ---------------------------------------------------------------------------

def list_available_years(db_path: str = DB_PATH) -> List[int]:
    """
    Return the list of fiscal years for which money-pool information exists.

    The data reside in the *dim_year* dimension table.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT fiscal_year FROM dim_year ORDER BY fiscal_year;")
        return [int(r[0]) for r in cur.fetchall()]


def get_quarterly_money_pool_amount(year: int, quarter: int, db_path: str = DB_PATH) -> float:
    """
    Retrieve the receivable/(payable) amount (in thousands of dollars) that
    Entergy Louisiana holds *for a single quarter* of the specified fiscal
    year.

    Positive value  -> receivable (asset)
    Negative value  -> payable   (liability)
    """
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("Quarter must be an integer between 1 and 4.")

    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fq.amount_thousands
            FROM fact_money_pool_quarterly fq
            JOIN dim_year dy ON dy.year_id = fq.year_id
            WHERE dy.fiscal_year = ? AND fq.quarter = ?;
            """,
            (year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No quarterly money-pool data for {year} Q{quarter}.")
        return float(row[0])


def get_total_money_pool_amount_for_year(year: int, db_path: str = DB_PATH) -> float:
    """
    Return the *annual* receivable/(payable) amount (in thousands of dollars)
    for the specified fiscal year.  This figure is pre-aggregated inside the
    *money_pool_summary* table.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.annual_amount_thousands
            FROM money_pool_summary s
            JOIN dim_year dy ON dy.year_id = s.year_id
            WHERE dy.fiscal_year = ?;
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            # Fallback: aggregate on the fly from the quarterly fact table.
            cur.execute(
                """
                SELECT SUM(fq.amount_thousands)
                FROM fact_money_pool_quarterly fq
                JOIN dim_year dy ON dy.year_id = fq.year_id
                WHERE dy.fiscal_year = ?;
                """,
                (year,),
            )
            row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(f"No money-pool information available for fiscal year {year}.")
        return float(row[0])


def compute_percent_change(old_value: float, new_value: float) -> float:
    """
    Calculate the percentage change between *old_value* and *new_value* using
    the finance convention:  ((new - old) / |old|) * 100.

    If *old_value* is zero, we return positive infinity.
    """
    if old_value == 0:
        return float("inf")
    return (new_value - old_value) / abs(old_value) * 100.0

# ---------------------------------------------------------------------------
# NOISY / DISTRACTION TOOLS (these are *not* required to solve the task but
# are provided so that the search space is more challenging for the agent)
# ---------------------------------------------------------------------------

def get_cash_flow_transactions(start_date: str, end_date: str, limit: int = 20, db_path: str = DB_PATH) -> List[Tuple[str, float, str]]:
    """
    Retrieve up to *limit* arbitrary cash-flow transactions whose `tx_date` lies
    in the inclusive range [`start_date`, `end_date`].  Each returned row is a
    tuple: (tx_date ISO-8601, amount, description).

    This information is *irrelevant* to the target question.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT tx_date, amount, description
            FROM cash_flow_transactions
            WHERE tx_date BETWEEN ? AND ?
            ORDER BY RANDOM()
            LIMIT ?;
            """,
            (start_date, end_date, limit),
        )
        return [(r[0], float(r[1]), r[2]) for r in cur.fetchall()]


def sum_cash_flow_for_year(year: int, db_path: str = DB_PATH) -> float:
    """
    Return the net cash-flow amount (sum of *amount*) for all transactions that
    occurred in the specified *calendar* year.  This is provided purely as a
    decoy tool.
    """
    start = f"{year}-01-01"
    end = f"{year}-12-31"
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount) FROM cash_flow_transactions
            WHERE tx_date BETWEEN ? AND ?;
            """,
            (start, end),
        )
        row = cur.fetchone()
        return float(row[0] or 0.0)

# ---------------------------------------------------------------------------
# __all__ so that agent frameworks can automatically export the correct symbol
# names.
# ---------------------------------------------------------------------------

__all__ = [
    "list_available_years",
    "get_quarterly_money_pool_amount",
    "get_total_money_pool_amount_for_year",
    "compute_percent_change",
    "get_cash_flow_transactions",
    "sum_cash_flow_for_year",
]