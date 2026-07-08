import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"  # default path used by the generators

# ---------------------------------------------------------------------------
# Helper – internal use only (NOT exposed as a tool).
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: tuple = ()) -> List[tuple]:
    """Execute a read-only query against the synthetic finance database."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return every distinct company/index name that has performance data."""
    rows = _run_query("SELECT DISTINCT company FROM performance_returns ORDER BY company;")
    return [r[0] for r in rows]


def get_available_date_codes() -> List[str]:
    """Return every distinct date code (e.g. '12/07') for which data exists."""
    rows = _run_query("SELECT DISTINCT date_code FROM performance_returns ORDER BY date_code;")
    return [r[0] for r in rows]


def get_cumulative_return(company_name: str, date_code: str) -> float:
    """Return the cumulative total return for a given company at a specific date code.

    Example:
        get_cumulative_return("e*trade financial corporation", "12/07") -> 73.05
    """
    rows = _run_query(
        """
        SELECT cumulative_return
        FROM performance_returns
        WHERE LOWER(company) = LOWER(?) AND date_code = ?
        LIMIT 1;
        """,
        (company_name, date_code),
    )
    if not rows:
        raise ValueError(
            f"No return found for company '{company_name}' at date code '{date_code}'."
        )
    return float(rows[0][0])


def compute_absolute_difference(value_a: float, value_b: float, decimals: int = 2) -> float:
    """Return |value_a - value_b| rounded to the given number of decimals."""
    return round(abs(value_a - value_b), decimals)
