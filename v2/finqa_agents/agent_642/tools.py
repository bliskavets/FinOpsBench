import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # all tools will query this local SQLite file


def _connect():
    """Internal helper to create a read-only connection to the finance DB."""
    # `uri=true` allows us to open the database in read-only mode so that tools
    # cannot accidentally modify the synthetic environment.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ==== Core tools that are actually necessary to solve the task ====

def get_interest_expense_for_year(year: int) -> int:
    """Return the interest expense (in thousands of dollars) associated with
    the company’s long-term subordinated notes for a single calendar *year*.

    Parameters
    ----------
    year : int
        Calendar year for which the expense should be fetched (e.g., 2016).

    Returns
    -------
    int
        Interest expense for that year (thousands of USD). If no value is
        found, an exception is raised.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT expense_thousands
            FROM interest_expenses
            WHERE year = ? AND note_type = 'long-term subordinated'
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No interest-expense data found for year {year}.")
        return row[0]


def list_years_with_interest_expense() -> List[int]:
    """Return a list of all calendar years for which interest-expense data is
    available for the long-term subordinated notes.

    The list is sorted in ascending order (e.g., [2014, 2015, 2016]).
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT year
            FROM interest_expenses
            WHERE note_type = 'long-term subordinated'
            ORDER BY year ASC
            """
        )
        return [row[0] for row in cur.fetchall()]


# ==== Convenience utilities (could be used by the agent) ====

def add_values(values: List[int]) -> int:
    """Return the arithmetic sum of all integers in *values*.

    This helper exists so that an agent can perform a clean numerical addition
    via a tool call instead of executing raw Python code inside the reasoning
    loop (which many constrained tool-calling frameworks disallow).
    """
    return sum(values)
