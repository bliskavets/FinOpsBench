import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

def get_net_cash_used_in_financing_activities(year: int, db_path: Optional[str] = None) -> float:
    """Return the net cash used in financing activities (in millions USD) for the
    requested fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2007)
    db_path : str, optional
        Path to the SQLite database. Defaults to the synthetic finance DB
        created by `synthetic_db_generator.py`.
    """
    if db_path is None:
        db_path = DB_PATH

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT net_cash_used
        FROM financing_activities
        WHERE year = ?;
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No entry found for year {year} in financing_activities table.")

    return row[0]  # signed numeric value (millions USD)


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate the percentage change from *old_value* to *new_value*.

    The conventional financial formula is used:
        (new_value - old_value) / old_value * 100

    The sign of the result is preserved.  For example, moving from
    -2,061 to -2,547 (both negative) yields a positive 23.6 % change,
    indicating a 23.6 % larger cash outflow.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base value of 0.")
    return (new_value - old_value) / old_value * 100.0