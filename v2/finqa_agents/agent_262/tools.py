import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Return a read-only connection to the synthetic finance database."""
    # The URI mode `mode=ro` opens the database read-only which is sufficient for tools.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tools that expose ONLY the specific data points required to solve the task.
# ---------------------------------------------------------------------------

def get_year_end_cash_balance(year: int) -> Optional[float]:
    """Return the cash, cash equivalents & marketable securities balance (in millions USD) at 31-Dec of the given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2013).

    Returns
    -------
    Optional[float]
        The balance in millions, or ``None`` if the year is not present in the DB.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance FROM cash_investments WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_interest_income(year: int) -> Optional[float]:
    """Return the interest income (in millions USD) earned during the specified year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2013).

    Returns
    -------
    Optional[float]
        The interest income in millions, or ``None`` if the year is not present in the DB.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT interest_income FROM cash_investments WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


# A small utility tool that intentionally does NOT reveal both numbers at once,
# forcing the agent to call at least two tools (one hop for the numerator, one
# for the denominator) before it can compute the final answer.

def compute_simple_return(numerator: float, denominator: float, as_percentage: bool = False) -> float:
    """Helper to compute a simple rate of return.

    This tool does **not** fetch any data from the database—it only performs
    arithmetic, encouraging multi-hop reasoning (data retrieval \u2192 math).

    Parameters
    ----------
    numerator : float
        The amount earned (interest income).
    denominator : float
        The amount invested (ending balance).
    as_percentage : bool, optional
        If ``True`` the result is returned *already multiplied by 100*.
        Otherwise the decimal form is returned.  Default ``False``.

    Returns
    -------
    float
        The return, either in decimal (e.g., 0.015) or percent (e.g., 1.5).
    """
    if denominator == 0:
        raise ValueError("Denominator may not be zero when computing returns.")
    result = numerator / denominator
    return result * 100 if as_percentage else result