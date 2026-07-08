import sqlite3
from typing import Dict, List, Optional

DB_PATH = "synthetic_finance.db"  # default path produced by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Core data-access helpers (used – directly or indirectly – to answer task)
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a live sqlite3.Connection (caller must close)."""
    return sqlite3.connect(db_path or DB_PATH)


def get_quarter_balance(year: int, quarter: int, db_path: Optional[str] = None) -> int:
    """Return the closing balance (in thousands) for *year* / *quarter*.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g. 2009).
    quarter : int
        Fiscal quarter (1-4).  Only Q4 corresponds to the year-end figure.
    db_path : str, optional
        Alternate database location – mainly for unit-tests.
    """
    if quarter not in (1, 2, 3, 4):
        raise ValueError("quarter must be 1, 2, 3 or 4")

    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance FROM quarterly_balances
            WHERE year = ? AND quarter = ?;
            """,
            (year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Balance for Y{year} Q{quarter} not found in DB")
        return row[0]
    finally:
        conn.close()


def list_quarterly_balances(year: int, db_path: Optional[str] = None) -> List[int]:
    """Return a list with the 4 quarterly balances for *year* in chronological order."""
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT quarter, balance FROM quarterly_balances
            WHERE year = ? ORDER BY quarter ASC;
            """,
            (year,),
        )
        rows = cur.fetchall()
        if len(rows) != 4:
            raise ValueError(f"Expected 4 quarters for {year}, found {len(rows)}")
        # rows are (quarter, balance); already ordered
        return [bal for _, bal in rows]
    finally:
        conn.close()


def year_end_balance(year: int, db_path: Optional[str] = None) -> int:
    """Convenience wrapper that returns the Q4 balance for *year*."""
    return get_quarter_balance(year, 4, db_path=db_path)

# ---------------------------------------------------------------------------
# Financial mathematics helpers
# ---------------------------------------------------------------------------

def calculate_percentage_increase(start_value: float, end_value: float, precision: int = 4) -> float:
    """Compute percentage increase from *start_value* to *end_value*.

    E.g. (110-100)/100*100 = 10.0. Returned value is rounded to *precision*
    decimals.
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing % increase")
    pct = (end_value - start_value) / start_value * 100.0
    return round(pct, precision)


def format_percentage(value: float, decimals: int = 2) -> str:
    """Return a human-readable percentage string with *decimals* decimal places."""
    return f"{value:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Distraction / decoy utilities (not required for the target answer)
# ---------------------------------------------------------------------------

def total_executive_salary(year: int, db_path: Optional[str] = None) -> int:
    """Sum of all executive salaries (in $000) for the supplied *year*.
    Function is intentionally unrelated to the question to misdirect naïve agents."""
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT COALESCE(SUM(salary_k), 0) FROM executive_salaries WHERE year = ?;",
            (year,),
        )
        (total,) = cur.fetchone()
        return total or 0
    finally:
        conn.close()


def average_quarterly_balance(year: int, db_path: Optional[str] = None) -> float:
    """Return the average of the four quarterly balances for *year* (in thousands)."""
    balances = list_quarterly_balances(year, db_path)
    return sum(balances) / 4.0
