import sqlite3
from pathlib import Path
from typing import List, Dict, Union

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Helper (internal – NOT exposed to the agent through the tool interface)
###############################################################################

def _fetch_single(year: int, category: str) -> Union[float, None]:
    """Internal helper that fetches a single numeric value from the database.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g. 2009).  The special value 9999 is used
        in the database to represent the ``thereafter`` column in the public
        filing.
    category : str
        Obligation category name as stored in the database.

    Returns
    -------
    float | None
        Dollar amount in *millions* or ``None`` if the row is not found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
          FROM contractual_obligations
         WHERE year = ? AND category = ?
        """,
        (year, category),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

###############################################################################
# Public tools – these functions are available for the agent.
###############################################################################

def get_available_categories() -> List[str]:
    """Return a list of unique obligation categories stored in the database.

    Example
    -------
    >>> get_available_categories()
    ['maturities of long-term debt', 'debt obligations with right of offset',
     'lease obligations', 'purchase obligations', 'total']
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM contractual_obligations")
    categories = [row[0] for row in cur.fetchall()]
    conn.close()
    return categories


def get_obligation_amount(year: int, category: str) -> float:
    """Return the contractual obligation *amount* (in millions of dollars).

    Parameters
    ----------
    year : int
        Calendar year as four-digit integer.  Use ``9999`` for the *thereafter*
        bucket.
    category : str
        One of the entries obtained via :pyfunc:`get_available_categories`.

    Returns
    -------
    float
        Dollar amount (in millions).  A ``ValueError`` is raised if the record
        is missing so that the calling agent can react accordingly.
    """
    value = _fetch_single(year, category)
    if value is None:
        raise ValueError(
            f"No data found for category='{category}' and year='{year}'.")
    return value


def get_total_contractual_obligations(year: int) -> float:
    """Return *total* contractual obligations for a given year (in millions)."""
    return get_obligation_amount(year, "total")


# A couple of additional granular tools which may, or may not, be useful
# depending on the reasoning path chosen by the agent.

def get_maturities_of_long_term_debt(year: int) -> float:
    """Shortcut for the *maturities of long-term debt* obligation amount."""
    return get_obligation_amount(year, "maturities of long-term debt")


def get_lease_obligations(year: int) -> float:
    """Retrieve the *lease obligations* amount for the specified year."""
    return get_obligation_amount(year, "lease obligations")


def get_purchase_obligations(year: int) -> float:
    """Retrieve the *purchase obligations* amount for the specified year."""
    return get_obligation_amount(year, "purchase obligations")
