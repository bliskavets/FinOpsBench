import sqlite3
from functools import wraps
from typing import List, Tuple, Optional

"""
This module exposes a richer set of *tools* (callable Python functions) that
an agent can leverage to reason over the augmented synthetic finance database
(`synthetic_finance.db`).  The API surface is intentionally larger than what
is strictly required so that an agent must identify which sequence of calls
is relevant to the task.

Important tables in the augmented DB (see `synthetic_db_generator_augmented.py`):
    • obligation_accounts
    • obligation_balance_snapshots
    • obligation_adjustments            – mostly noise / distraction
    • fiscal_year_metadata              – noise / distraction

Useful high-level tool flow to obtain the January-1 balances for ARO:
    1. Call `find_obligation_ids_by_keyword('asset retirement')` → [1]
    2. For each fiscal year (2002, 2003) call
       `get_opening_balance_for_year(obligation_id, year)` → amount
    3. Finally use `compute_arithmetic_mean(v1, v2)` to get the answer.

The module purposefully *does not* expose any function that would allow an
agent to run arbitrary SQL queries.
"""

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Helper: context-managed DB connection decorator
# ---------------------------------------------------------------------------

def _with_connection(func):
    """Decorator that opens/closes an SQLite connection around *func* call."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            result = func(conn, *args, **kwargs)
        finally:
            conn.close()
        return result

    return wrapper


# ---------------------------------------------------------------------------
# Core, task-relevant tools
# ---------------------------------------------------------------------------

@_with_connection
def find_obligation_ids_by_keyword(conn: sqlite3.Connection, keyword: str) -> List[int]:
    """Return a list of *obligation_id*s whose *description* or *code* contains
    the supplied *keyword* (case-insensitive).

    Example:
        >>> find_obligation_ids_by_keyword("asset retirement")  # → [1]
    """
    cur = conn.cursor()
    like_pattern = f"%{keyword.lower()}%"
    cur.execute(
        """
        SELECT obligation_id
        FROM obligation_accounts
        WHERE lower(description) LIKE ? OR lower(obligation_code) LIKE ?;
        """,
        (like_pattern, like_pattern),
    )
    rows = cur.fetchall()
    return [int(r[0]) for r in rows]


@_with_connection
def get_opening_balance_for_year(
    conn: sqlite3.Connection, obligation_id: int, fiscal_year: int
) -> Optional[float]:
    """Return the *January-1* balance (amount in millions) for the given
    *obligation_id* and *fiscal_year*.

    If no record is found, ``None`` is returned instead of raising.
    """

    jan_first = f"{fiscal_year}-01-01"
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM obligation_balance_snapshots
        WHERE obligation_id = ? AND as_of_date = ?;
        """,
        (obligation_id, jan_first),
    )
    row = cur.fetchone()
    return None if row is None else float(row[0])


def compute_arithmetic_mean(value_a: float, value_b: float) -> float:
    """Return the arithmetic mean of the two provided numbers."""
    return (value_a + value_b) / 2.0


# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

@_with_connection
def list_all_obligation_codes(conn: sqlite3.Connection) -> List[Tuple[int, str]]:
    """Return a list of *(obligation_id, obligation_code)* tuples for *all*
    accounts present in the database.
    """
    cur = conn.cursor()
    cur.execute("SELECT obligation_id, obligation_code FROM obligation_accounts ORDER BY obligation_id;")
    return [(int(r[0]), r[1]) for r in cur.fetchall()]


@_with_connection
def get_inflation_rate_for_year(conn: sqlite3.Connection, year: int) -> Optional[float]:
    """Return the stored inflation rate (%) for *year*. Primarily noise."""
    cur = conn.cursor()
    cur.execute("SELECT inflation_rate_pct FROM fiscal_year_metadata WHERE year = ?;", (year,))
    row = cur.fetchone()
    return None if row is None else float(row[0])


@_with_connection
def get_total_adjustment_for_year(
    conn: sqlite3.Connection, obligation_id: int, year: int
) -> float:
    """Aggregate (sum) all *amount_delta*s in *obligation_adjustments* for the
    provided *obligation_id* within the specified calendar *year*.  This data
    is **not** needed for the main task but can mislead an unwary agent.
    """
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(amount_delta), 0.0)
        FROM obligation_adjustments
        WHERE obligation_id = ?
          AND substr(adjust_date, 1, 4) = ?;
        """,
        (obligation_id, str(year)),
    )
    return float(cur.fetchone()[0])


# The list of exported names that an external agent will be able to import.
__all__ = [
    "find_obligation_ids_by_keyword",
    "get_opening_balance_for_year",
    "compute_arithmetic_mean",
    # Supplementary
    "list_all_obligation_codes",
    "get_inflation_rate_for_year",
    "get_total_adjustment_for_year",
]