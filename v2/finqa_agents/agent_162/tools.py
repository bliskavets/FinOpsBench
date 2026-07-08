import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def get_avg_daily_var(category: str, year: int) -> float:
    """
    Return the average daily VaR (in millions) recorded for a given risk
    category and calendar year.

    Example:
        >>> get_avg_daily_var("interest rates", 2016)
        45.0
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value_million
        FROM   avg_daily_var
        WHERE  LOWER(category) = LOWER(?)
        AND    year = ?
        """,
        (category, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No VaR entry for category='{category}', year={year}.")
    # Row contains a single column (value_million)
    return float(row[0])


def list_var_categories() -> List[str]:
    """
    Return a list of all distinct risk-category names for which VaR data exists
    in the database. Mainly useful for exploration.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM avg_daily_var ORDER BY category")
    categories = [r[0] for r in cur.fetchall()]
    conn.close()
    return categories
