import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection():
    """Internal helper to obtain a read-only connection to the SQLite DB."""
    # The database is local to the working directory; open in read-only mode to
    # avoid accidental writes by the agent.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def get_percentage_rental_amount_thousands(year: int) -> int:
    """
   Return the percentage-rental amount for the specified fiscal *year* expressed
    **in thousands of dollars**.

    Parameters
    ----------
    year : int
        The fiscal year (e.g., 2011).

    Returns
    -------
    int
        The rental amount for that year, in thousands of dollars.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_thousands FROM percentage_rentals WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for year {year}.")
        return row[0]


def sum_two_numbers(a: int, b: int) -> int:
    """Return the arithmetic sum of *a* and *b*.

    This primitive arithmetic tool is intentionally provided so that an agent
    has to compose multiple tool calls (fetch amounts and then add them) rather
    than receiving a pre-computed total in a single call.
    """
    return a + b


def convert_thousands_to_dollars(amount_thousands: int) -> int:
    """Convert an amount expressed in *thousands of dollars* to **dollars**.

    For example, 8,482 (thousands) -> 8,482,000.
    """
    return amount_thousands * 1000