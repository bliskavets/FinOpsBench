import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _fetchone(query: str, params: tuple):
    """Internal helper to run a select returning a single value from the finance DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH}. Generate it via synthetic_db_generator.py first."
        )

    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()

    if row is None:
        raise ValueError("No data returned for the given query parameters.")
    return row[0]


# =========================  Public tools  ==========================


def fetch_contribution_expense_for_year(year: int) -> float:
    """
    Return the 401(k) contribution expense for the specified *year* (in millions of USD).
    Example: fetch_contribution_expense_for_year(2006) -> 5.7
    """
    query = "SELECT amount_million FROM contribution_expense WHERE fiscal_year = ?"
    return float(_fetchone(query, (year,)))


def list_years_with_contribution_data() -> List[int]:
    """
    Provide a list of fiscal years for which the database contains 401(k) contribution
    expense data.  Useful if the agent wants to explore what years are available
    before pulling individual numbers.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH}. Generate it via synthetic_db_generator.py first."
        )

    conn = sqlite3.connect(str(DB_PATH))
    try:
        years = [row[0] for row in conn.execute("SELECT fiscal_year FROM contribution_expense ORDER BY fiscal_year")]  # noqa: E501
    finally:
        conn.close()
    return years


def compute_percentage_change(new_value: float, old_value: float, *, precision: int = 0) -> str:
    """
    Compute the percentage change from *old_value* to *new_value*.

    The result is returned as a human-readable string such as "10%" or "9.3%"
    depending on the *precision* requested (number of decimals).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero to compute percentage change.")

    pct = (new_value - old_value) / old_value * 100.0
    fmt = f"{{:.{precision}f}}%" if precision > 0 else "{:.0f}%"
    return fmt.format(pct)
