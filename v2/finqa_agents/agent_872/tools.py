import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path produced by synthetic_db_generator.py

############################################################
# Finance analysis helper tools built on top of the SQLite #
# database.  They provide *safe*, *narrow* access patterns  #
# that an autonomous agent can compose to solve the task.  #
############################################################

def _fetch_one(query: str, params: tuple) -> Optional[int]:
    """Internal helper to run a SELECT that should return a single row with
    a single integer column.  Returns None if no row is found."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]

# ------------------------------------------------------------------
# Public tools
# ------------------------------------------------------------------

def get_reported_net_revenue(year: int) -> Optional[int]:
    """Return the officially reported net revenue (in millions) for the given
    fiscal *year*.

    Parameters
    ----------
    year : int
        The fiscal year of interest.

    Returns
    -------
    Optional[int]
        The net revenue in millions of dollars, or None if the year is not
        present in the database.
    """
    query = "SELECT net_revenue_millions FROM wholesale_net_revenue WHERE year = ?;"
    return _fetch_one(query, (year,))


def get_revenue_component_amount(year: int, description_keyword: str) -> Optional[int]:
    """Fetch the signed contribution (in millions) of a specific revenue component
    for the supplied *year*.

    The component is identified through a *description_keyword* – a case-insensitive
    substring that must appear in the component's textual description.

    Examples
    --------
    >>> get_revenue_component_amount(2016, "fitzpatrick")
    41
    >>> get_revenue_component_amount(2016, "nuclear fuel")
    68
    """
    query = (
        "SELECT amount_millions "
        "FROM revenue_components "
        "WHERE year = ? AND LOWER(description) LIKE '%' || LOWER(?) || '%' "
        "LIMIT 1;"
    )
    return _fetch_one(query, (year, description_keyword))
