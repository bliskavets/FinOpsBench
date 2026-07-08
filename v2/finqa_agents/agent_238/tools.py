import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"


def _connect():
    """Internal helper to get a read-only SQLite connection to the synthetic database."""
    # `uri=True` allows us to open the DB in read-only mode with the file: URI schema.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tools that an agent can invoke
# ---------------------------------------------------------------------------

def get_debt_maturity_for_year(year: int) -> int:
    """Return the debt maturity amount (in USD millions) for the specified calendar year.

    Example: get_debt_maturity_for_year(2008) -> 22
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM debt_maturities
        WHERE year_label = ?
        """,
        (str(year),),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No debt-maturity record found for year {year}.")
    return row[0]


def list_debt_maturities(start_year: int, end_year: int) -> List[Tuple[int, int]]:
    """Return a list of (year, amount) pairs for all calendar years in the inclusive range.

    The list is sorted in ascending order of year.
    Example: list_debt_maturities(2006, 2008) -> [(2006, 155), (2007, 29), (2008, 22)]
    """
    years = [str(y) for y in range(start_year, end_year + 1)]
    placeholders = ",".join("?" for _ in years)
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT year_label, amount_millions
        FROM debt_maturities
        WHERE year_label IN ({placeholders})
        """,
        years,
    )
    rows = cur.fetchall()
    conn.close()
    # Convert the year labels back to int for caller convenience and sort.
    return sorted([(int(lbl), amt) for lbl, amt in rows], key=lambda x: x[0])


def compute_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of the numeric values provided.

    If the list is empty, raises a ValueError.
    Example: compute_average([10, 20, 30]) -> 20.0
    """
    if not numbers:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(numbers) / len(numbers)
