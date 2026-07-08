import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"


def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to run read-only queries against the sqlite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def list_available_fiscal_years() -> List[int]:
    """Return a list of fiscal years for which valuation allowance roll-forward data exists."""
    rows = _query_db("SELECT fiscal_year FROM valuation_allowances_rollforward ORDER BY fiscal_year;")
    return [r[0] for r in rows]


def get_beginning_balance(year: int) -> int:
    """Return the beginning balance (in thousands of dollars) for the specified fiscal year."""
    rows = _query_db(
        """
        SELECT beginning_balance
        FROM valuation_allowances_rollforward
        WHERE fiscal_year = ?
        LIMIT 1;
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"No data for fiscal year {year}")
    return rows[0][0]


def get_increase_amount(year: int) -> int:
    """Return the 'increase' component (in thousands) for the specified fiscal year.
    This tool is not directly required to answer the question but may be useful for
    deeper analysis or as a potential distraction for an agent.
    """
    rows = _query_db(
        """
        SELECT increase_amount
        FROM valuation_allowances_rollforward
        WHERE fiscal_year = ?
        LIMIT 1;
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"No data for fiscal year {year}")
    return rows[0][0]