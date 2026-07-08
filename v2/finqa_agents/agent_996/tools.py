import sqlite3
from functools import lru_cache
from typing import List

DB_PATH = "synthetic_finance.db"  # All tools connect to the same local file


@lru_cache(maxsize=None)
def _get_conn():
    """Return a cached SQLite connection so tools share the same connection."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Helper (INTERNAL) – not exposed as a tool.  All real tools must wrap SQL.
# ---------------------------------------------------------------------------

def _query_employee_comp(sql: str, params: tuple = ()) -> List[tuple]:
    cur = _get_conn().cursor()
    cur.execute(sql, params)
    return cur.fetchall()


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (visible to the agent)
# ---------------------------------------------------------------------------

def list_employee_compensation_balance_periods() -> List[str]:
    """
    Return a list of all period labels (strings) for which a BALANCE entry exists
    in the employee-compensation category.  Example returned values:
        ["balance at january 1 2010", "balance at december 31 2010", ...]

    This tool helps the agent discover which balance dates are recorded before
    choosing a specific one.
    """
    rows = _query_employee_comp(
        """
        SELECT DISTINCT period FROM avondale_restructuring
        WHERE category = 'employee compensation' AND period LIKE 'balance%'
        ORDER BY period;
        """,
    )
    return [r[0] for r in rows]


def get_employee_compensation_balance(period_label: str) -> int:
    """
    Given a textual period label exactly matching one from
    list_employee_compensation_balance_periods(), return the integer amount (in
    millions) recorded for the employee-compensation BALANCE for that period.

    Example
    -------
    >>> get_employee_compensation_balance("balance at december 31 2010")
    27
    """
    rows = _query_employee_comp(
        """
        SELECT amount FROM avondale_restructuring
        WHERE category = 'employee compensation' AND period = ?
        LIMIT 1;
        """,
        (period_label,),
    )
    if not rows:
        raise ValueError(f"No employee-compensation balance found for '{period_label}'.")
    return rows[0][0]


def list_all_employee_compensation_movements_2011() -> List[tuple]:
    """
    Return all 2011 employee compensation movements (payments, adjustments, etc.)
    as a list of tuples: (period_label, amount).  BALANCE rows are omitted. The
    agent can use this information for alternative reasoning paths if it prefers
    to reconstruct the year-end balance rather than fetch it directly.
    """
    rows = _query_employee_comp(
        """
        SELECT period, amount FROM avondale_restructuring
        WHERE category = 'employee compensation'
          AND period NOT LIKE 'balance%'
          AND period LIKE '%2011%';
        """,
    )
    return rows