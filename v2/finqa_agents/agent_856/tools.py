import sqlite3
from typing import List, Tuple, Optional

"""
A collection of high-level helper functions ("tools") that an agent can call in
order to reason about the Entergy net-revenue scenario.  Each tool hides the
raw SQL details and exposes only the specific pieces of information that are
useful for solving the task.

All tools read from the SQLite database created by ``synthetic_db_generator.py``
(the default file name is ``synthetic_finance.db``).  No direct SQL access is
exposed to the agent – everything must be retrieved through these functions.

Design philosophy
-----------------
To encourage multi-step reasoning we purposefully split the information flow
into several granular tools: the agent first has to discover which years are
available, then fetch the net-revenue values for the two years of interest,
then compute their difference on its own, and finally obtain the variance
amount for the "retail electric price" item.  Only after collecting all these
pieces can the agent calculate the required percentage.
"""

# Default location of the SQLite database.  If the user has generated the DB
# with a non-default name, they can override this by setting the environment
# variable ``SYNTHETIC_FINANCE_DB``.
import os
DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[str] = None):
    """Return a SQLite connection to the synthetic finance database."""
    return sqlite3.connect(db_path or DEFAULT_DB_PATH)


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a list of years for which net-revenue data is available."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM net_revenue_year ORDER BY year")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_net_revenue(year: int) -> float:
    """Return the net revenue (in millions) for the specified *year*."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT net_revenue FROM net_revenue_year WHERE year = ?", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net-revenue record found for year {year}.")
    return row[0]


def list_variance_items() -> List[str]:
    """Return the list of all variance item names present in the database."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT item FROM revenue_variance ORDER BY item")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_variance_amount(item_name: str) -> float:
    """Return the *amount* (in millions) associated with a specific variance item.

    Parameters
    ----------
    item_name : str
        The description of the variance item exactly as stored in the DB, e.g.
        "retail electric price".
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT amount FROM revenue_variance WHERE item = ?", (item_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown variance item: {item_name!r}")
    return row[0]


def compute_net_revenue_change(start_year: int, end_year: int) -> float:
    """Return *end_year net revenue – start_year net revenue* (in millions)."""
    start_rev = get_net_revenue(start_year)
    end_rev = get_net_revenue(end_year)
    return end_rev - start_rev
