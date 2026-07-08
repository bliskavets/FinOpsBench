import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_FILE = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the synthetic database.
    The function will raise FileNotFoundError if the database has not yet been
    generated.  All tools rely on this helper so that the connection handling
    is centralised in a single place.
    """
    if not DB_FILE.exists():
        raise FileNotFoundError(
            f"The database {DB_FILE} was not found. Run synthetic_db_generator.py first."
        )
    # The URI trick with mode=ro prevents the tools from performing any write
    # operations and keeps the interface purely read-only.
    return sqlite3.connect(f"file:{DB_FILE}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def list_expense_items_for_year(year: int) -> List[str]:
    """Return a list of all corporate-expense item names that have a value
    recorded for the specified year.

    Example
    -------
    >>> list_expense_items_for_year(2015)
    ['general and administrative expense',
     'defined benefit plan income',
     'defined benefit plan recognition of actuarial losses',
     'norcraft transaction costs',
     'total corporate expenses']
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT item
            FROM corporate_expenses
            WHERE year = ?
            ORDER BY item COLLATE NOCASE
            """,
            (year,),
        )
        return [row[0] for row in cursor.fetchall()]


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_expense_value(item: str, year: int) -> float:
    """Return the numeric value (in millions of USD) for a given item and year.
    The sign of the number is preserved exactly as in the database so that the
    calling agent may decide whether to use the absolute figure or the signed
    figure depending on the context of the question.

    Example
    -------
    >>> get_expense_value('defined benefit plan income', 2015)
    6.1
    >>> get_expense_value('defined benefit plan recognition of actuarial losses', 2015)
    -2.5
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT value
            FROM corporate_expenses
            WHERE item = ? AND year = ?
            """,
            (item.lower(), year),
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"No record found for item '{item}' in year {year}.")
        return float(row[0])


# ---------------------------------------------------------------------------
# Tool 3 (optional convenience)
# ---------------------------------------------------------------------------

def get_total_corporate_expenses(year: int) -> float:
    """Return the *total corporate expenses* line for a given year.
    This tool is *not* required to answer the target question but is exposed to
    provide a realistic-looking set of utilities and to potentially distract
    an agent that does not follow the optimal reasoning chain.
    """
    return get_expense_value("total corporate expenses", year)
