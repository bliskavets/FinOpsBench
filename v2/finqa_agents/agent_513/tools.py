import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"


def _get_connection(db_path: str = DB_PATH):
    """Internal helper that returns a read-only connection to the SQLite file.
    A URI is used to prevent the caller from accidentally writing to the DB.
    """
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools that an agent can call.
# ---------------------------------------------------------------------------

def get_money_pool_balances(start_year: int, end_year: int) -> List[Tuple[int, int]]:
    """Retrieve money-pool balances (in thousands) for the inclusive
    range of years provided.  Each row is returned as a tuple: (year, amount).

    An amount < 0 represents a payable (owed **to** the money-pool).
    An amount > 0 represents a receivable (owed **from** the money-pool).
    """
    if start_year > end_year:
        raise ValueError("start_year must not exceed end_year")

    query = """
        SELECT year, amount_thousands
        FROM   money_pool_balances
        WHERE  year BETWEEN ? AND ?
        ORDER  BY year ASC;
    """
    with _get_connection() as conn:
        rows = conn.execute(query, (start_year, end_year)).fetchall()
    return [(int(r[0]), int(r[1])) for r in rows]


def filter_payables(balances: List[Tuple[int, int]]) -> List[int]:
    """Given a list of (year, amount) tuples, return a list of *absolute* payable
    amounts.  Only negative balances are treated as payables.  The returned
    figures are positive integers representing the magnitude of each payable.
    """
    payables = []
    for _year, amount in balances:
        if amount < 0:
            payables.append(abs(amount))
    return payables


def sum_amounts(values: List[int]) -> int:
    """Return the arithmetic sum of the supplied numeric values."""
    return sum(values)
