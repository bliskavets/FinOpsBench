import sqlite3
from pathlib import Path
from typing import List

# Default path to the synthetic database created by synthetic_db_generator.py
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection():
    """Internal helper that returns a connection to the SQLite database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"The synthetic finance database was not found at {DB_PATH}. "
            "Run synthetic_db_generator.py first."
        )
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Primary tools that an agent can use to retrieve information necessary to
# answer the question.
# ---------------------------------------------------------------------------

def get_available_years_of_deductions() -> List[int]:
    """Return a list of years for which deduction information is available.

    The years are returned in ascending order. An agent can use this list to
    iterate over years and fetch the corresponding deduction amounts via other
    tools.
    """
    conn = _get_connection()
    try:
        cursor = conn.execute(
            "SELECT year FROM yearly_deductions ORDER BY year ASC"
        )
        years = [row[0] for row in cursor.fetchall()]
        return years
    finally:
        conn.close()


def get_deduction_amount_absolute(year: int) -> float:
    """Return the absolute value of deductions for a specific year.

    Parameters
    ----------
    year : int
        The fiscal year for which the deduction amount is requested.

    Returns
    -------
    float
        The absolute amount of deductions (i.e., without the leading minus
        sign that appeared in the original statement).
    """
    conn = _get_connection()
    try:
        cursor = conn.execute(
            "SELECT amount FROM yearly_deductions WHERE year = ?", (year,)
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"No deduction data found for year {year}.")
        return float(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not needed for the final answer but made
# available to the agent). These can potentially lead the agent down an
# unhelpful path if used indiscriminately.
# ---------------------------------------------------------------------------

def get_total_deductions_sum() -> float:
    """Return the total sum of all deduction amounts across every year.

    This tool is *not* required for computing the average but might be falsely
    perceived as a direct route to the answer if the agent doesn’t reason
    carefully. It is intentionally provided to add complexity to the tool
    choice landscape.
    """
    conn = _get_connection()
    try:
        cursor = conn.execute("SELECT SUM(amount) FROM yearly_deductions")
        total = cursor.fetchone()[0] or 0.0
        return float(total)
    finally:
        conn.close()