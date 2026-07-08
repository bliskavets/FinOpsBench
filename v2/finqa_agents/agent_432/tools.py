import sqlite3
from functools import lru_cache
from typing import Optional

DB_PATH = "synthetic_finance.db"  # the database file name that the generator script creates

#######################################################################
#                               Helpers                               #
#######################################################################

def _connect():
    """Create a read-only connection to the local sqlite database."""
    # SQLite does not have an explicit read-only flag that works cross-platform
    # for file connections, so we simply open a normal connection and rely on
    # callers not to mutate state.
    return sqlite3.connect(DB_PATH)


#######################################################################
#                                Tools                                #
#######################################################################

def get_contractual_obligation_for_year(category: str, year: int) -> Optional[int]:
    """Return the contractual-obligation amount (in millions) for a given
    category and year.

    Parameters
    ----------
    category : str
        The label of the contractual-obligation row (e.g. "total", 
        "long_term_debt_incl_interest").  The lookup is case-insensitive.
    year : int
        The single calendar year used in the financial statement’s column
        header.  Only 2019 is strictly necessary for the current task, but the
        tool is generic to remain reusable.

    Returns
    -------
    Optional[int]
        The amount in millions or ``None`` if the category/year pair is not
        found.
    """
    if year != 2019:
        raise ValueError("Synthetic database only stores the 2019 column in an atomic form for this exercise.")

    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT year_2019 FROM contractual_obligations WHERE lower(category)=lower(?) LIMIT 1;",
            (category,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_remaining_private_equity_commitment() -> int:
    """Return the outstanding (unfunded) commitment for the private-equity
    programme (in millions).  This corresponds to the ``remaining_commitment``
    figure disclosed in the footnotes of the filing.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT remaining_commitment FROM private_equity_commitments WHERE id = 1;"
        )
        value = cur.fetchone()
        if value is None:
            raise RuntimeError("Private-equity commitment record missing from database.")
        return value[0]
