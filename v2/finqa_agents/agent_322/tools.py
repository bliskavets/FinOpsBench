import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"


def _connect():
    """Internal helper to get a read-only connection to the finance DB."""
    # SQLite URI for read-only mode; if the file does not exist this will fail loudly, which is fine.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def list_operating_lease_years() -> List[str]:
    """Return a list of all years (as strings) that have recorded operating premises lease commitments.
    The special bucket 'thereafter' is excluded because the question we care about
    usually focuses on concrete fiscal years.
    Example return value: ['2014', '2015', '2016', '2017', '2018']
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year FROM operating_premises_leases
            WHERE year != 'thereafter'
            ORDER BY year;
            """
        )
        return [row[0] for row in cur.fetchall()]


def get_operating_lease_amount(year: str) -> float:
    """Return the operating premises lease commitment amount (in millions USD) for a specific year.
    Example: get_operating_lease_amount('2014') -> 672.0
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount FROM operating_premises_leases
            WHERE year = ?;
            """,
            (year,),
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError(f"No operating lease data found for year '{year}'.")
        return float(result[0])


def compute_average(values: List[float]) -> float:
    """Utility tool that returns the arithmetic mean of a list of numeric values.
    Keeping such a helper as a separate tool forces an additional reasoning hop.
    """
    if not values:
        raise ValueError("compute_average called with an empty list.")
    return sum(values) / len(values)
