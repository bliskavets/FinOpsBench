import sqlite3
from typing import Union

_DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _get_connection(db_path: str = _DB_PATH):
    """Internal helper to obtain a SQLite connection. Not exposed as a tool."""
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def fetch_year_end_unrecognized_tax_balance(year: int) -> int:
    """
    Retrieve the year-end balance of unrecognized tax benefits for the specified fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year for which the balance at December 31 is requested.

    Returns
    -------
    int
        The balance (in millions of USD) recorded at December 31 of the given year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance_at_december_31
            FROM UnrecognizedTaxBenefits
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No balance information available for fiscal year {year}.")
        return row[0]


def compute_percentage_change(start_value: Union[int, float], end_value: Union[int, float]) -> str:
    """
    Calculate the percentage change from start_value to end_value, rounded to the nearest whole percent.

    Parameters
    ----------
    start_value : int | float
        The initial amount.
    end_value : int | float
        The final amount.

    Returns
    -------
    str
        The percentage change formatted as a string with a percent sign (e.g., "33%").
    """
    if start_value == 0:
        raise ZeroDivisionError("Cannot calculate percentage change because start_value is zero.")
    change = (end_value - start_value) / start_value * 100
    return f"{int(round(change))}%"