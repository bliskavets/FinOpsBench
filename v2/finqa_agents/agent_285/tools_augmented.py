import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location produced by the augmented DB generator


# ---------------------------
# Internal helper functions
# ---------------------------

def _get_connection():
    """Return a SQLite connection to the augmented synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


def _get_category_id(category_name: str, conn: sqlite3.Connection) -> int:
    """Return the primary-key id for a given category name (case-insensitive)."""
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id FROM money_pool_categories
        WHERE lower(name) = lower(?)
        """,
        (category_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown money-pool category: {category_name}")
    return row[0]


# ---------------------------
# Public tool functions
# ---------------------------

def list_available_categories() -> List[str]:
    """Return all money-pool categories known in the database.

    This is a discovery helper for agents that do not yet know the exact
    category names stored in the DB.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM money_pool_categories ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def list_years_with_receivable_data(start_year: int, end_year: int) -> List[int]:
    """Return the fiscal years in *[start_year, end_year]* that have recorded
    balances for the *Receivables* money-pool category.

    The function performs the necessary join logic so the agent does not have
    to deal with foreign keys directly.
    """
    with _get_connection() as conn:
        receivables_id = _get_category_id("Receivables", conn)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fy.year
            FROM fiscal_years AS fy
            JOIN money_pool_balances AS b ON b.fiscal_year_id = fy.id
            WHERE b.category_id = ? AND fy.year BETWEEN ? AND ?
            GROUP BY fy.year
            ORDER BY fy.year
            """,
            (receivables_id, start_year, end_year),
        )
        return [row[0] for row in cur.fetchall()]


def get_receivable_balance(year: int) -> int:
    """Return the *Receivables* money-pool balance (in thousands) for *year*."""
    with _get_connection() as conn:
        receivables_id = _get_category_id("Receivables", conn)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_thousands
            FROM money_pool_balances AS b
            JOIN fiscal_years AS fy ON fy.id = b.fiscal_year_id
            WHERE fy.year = ? AND b.category_id = ?
            """,
            (year, receivables_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No receivable balance recorded for year {year}.")
        return row[0]


# -------------  Distraction (non-essential) tools  -------------

def list_years_with_payable_data(start_year: int, end_year: int) -> List[int]:
    """Return years that have *Payables* balances in the requested interval.

    This tool is not required to answer the main question but may attract an
    unwary agent.
    """
    with _get_connection() as conn:
        payables_id = _get_category_id("Payables", conn)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fy.year
            FROM fiscal_years AS fy
            JOIN money_pool_balances AS b ON b.fiscal_year_id = fy.id
            WHERE b.category_id = ? AND fy.year BETWEEN ? AND ?
            GROUP BY fy.year
            ORDER BY fy.year
            """,
            (payables_id, start_year, end_year),
        )
        return [row[0] for row in cur.fetchall()]


def get_payable_balance(year: int) -> int:
    """Return the *Payables* balance (in thousands) for *year*.

    This is another non-essential helper, included to make the environment
    richer and potentially confusing.
    """
    with _get_connection() as conn:
        payables_id = _get_category_id("Payables", conn)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_thousands
            FROM money_pool_balances AS b
            JOIN fiscal_years AS fy ON fy.id = b.fiscal_year_id
            WHERE fy.year = ? AND b.category_id = ?
            """,
            (year, payables_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No payable balance recorded for year {year}.")
        return row[0]


__all__ = [
    "list_available_categories",
    "list_years_with_receivable_data",
    "get_receivable_balance",
    "list_years_with_payable_data",
    "get_payable_balance",
]
