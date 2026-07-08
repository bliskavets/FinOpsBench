import sqlite3
from pathlib import Path
from typing import List, Tuple

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection():
    """Internal helper that returns a read-only SQLite connection to the synthetic database."""
    # SQLite URI for read-only mode
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ------------------------------------------------------------
#                PUBLIC TOOL FUNCTIONS
# ------------------------------------------------------------

def get_all_years_with_share_price() -> List[int]:
    """
    Return a list of all calendar years for which an average share-repurchase
    price is stored in the system.
    Example: [2007, 2008, 2009]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM share_repurchases ORDER BY year ASC;")
        years = [row[0] for row in cur.fetchall()]
    return years


def get_average_price_for_year(year: int) -> float:
    """
    Given a calendar year, return the average price paid per share (in USD)
    for the company's share-repurchase activity that year.
    Raises ValueError if the year is not present in the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT avg_price_per_share FROM share_repurchases WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No share-repurchase data for year {year}.")
    return float(row[0])


def compute_percentage_change(start_price: float, end_price: float) -> int:
    """
    Compute the percentage change from `start_price` to `end_price` and return
    the result rounded to the nearest whole integer.  A negative value
    indicates a decrease.  For example, if start_price=82.95 and
    end_price=63.91, the output will be -23 (representing a 23% decrease).
    """
    if start_price == 0:
        raise ValueError("start_price cannot be zero when calculating percentage change.")

    pct = (end_price - start_price) / start_price * 100.0
    return int(round(pct))