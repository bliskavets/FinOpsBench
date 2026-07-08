import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection(db_path: Optional[str] = None):
    """Internal helper: open a read-only SQLite connection to the synthetic database."""
    path = db_path or _DB_PATH
    # sqlite3 supports URI filenames; open in read-only mode to be safe
    # On some platforms the URI mode has to be enabled via uri=True
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ----------------------------- PUBLIC TOOLS ----------------------------- #

def get_year_end_unrecognized_tax_benefit_balance(year: int, db_path: Optional[str] = None) -> int:
    """
    Retrieve the balance (in millions of USD) of unrecognized tax benefits as of
    December 31 for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year for which the year-end balance is requested (e.g. 2016).
    db_path : str, optional
        Path to the SQLite database file. If omitted the default synthetic path
        "synthetic_finance.db" is used.

    Returns
    -------
    int
        Balance in millions. Example: returns 352 for year=2016 with the default DB.
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT balance_dec_31_million FROM unrecognized_tax_benefits WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year {year} not present in the database.")
    return int(row[0])


def calculate_difference(later_year_balance: int, earlier_year_balance: int) -> int:
    """
    Compute the net change between two year-end balances.

    This helper exists so that the agent can perform an additional reasoning step
    without directly writing arithmetic in its own output. It simply returns
    (later_year_balance - earlier_year_balance).

    Parameters
    ----------
    later_year_balance : int
        Balance for the more recent year (e.g. 352).
    earlier_year_balance : int
        Balance for the prior year (e.g. 364).

    Returns
    -------
    int
        The net change in millions (e.g. -12).
    """
    return later_year_balance - earlier_year_balance


# A mapping for the agent framework (smol-agents expects a dict of callables)
__all__ = [
    "get_year_end_unrecognized_tax_benefit_balance",
    "calculate_difference",
]