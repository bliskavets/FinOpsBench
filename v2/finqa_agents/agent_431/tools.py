import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # All tools operate over this local SQLite file


def _fetch_single_value(query: str, params: tuple = ()) -> Union[float, None]:
    """Internal helper to execute a single-row, single-column SELECT and return the value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
#                        TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------

def get_current_reporting_year() -> str:
    """Return the financial reporting year that is considered *current* for the lease table.

    For the present scenario the disclosures are taken from the 2010 column which
    represents the obligations that are immediately due.  Returning this value
    as a dedicated tool forces the agent to use at least one additional hop to
    obtain the corresponding amount from the database.
    """
    return "2010"


def get_operating_lease_obligation(period: str) -> float:
    """Retrieve the operating lease obligation (in millions USD) for a given period.

    Parameters
    ----------
    period : str
        One of the period labels present in the disclosure table, e.g. "2010",
        "2011", …, "total".

    Returns
    -------
    float
        The amount in millions for the requested period. If the period does not
        exist, the function returns None.
    """
    query = "SELECT amount_millions FROM operating_lease_obligations WHERE period = ?"
    return _fetch_single_value(query, (period,))


def get_total_operating_lease_obligations() -> float:
    """Return the total operating lease obligations (in millions USD)."""
    query = "SELECT amount_millions FROM operating_lease_obligations WHERE period = 'total'"
    return _fetch_single_value(query)


# (An extra tool that is *not* needed to solve the task but may serve as a
# distraction for less capable agents.)

def get_capital_lease_obligation(period: str) -> float:
    """Retrieve capital lease obligations for the specified period (in millions USD)."""
    query = "SELECT amount_millions FROM capital_lease_obligations WHERE period = ?"
    return _fetch_single_value(query, (period,))