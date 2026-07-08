import sqlite3
import os
from typing import Literal

# Path to the sqlite file.  In every evaluation run the synthetic database
# generator is executed first, so the file is guaranteed to exist at this
# location.
DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

######################################################################
# Low-level helper (not exposed as a tool)
######################################################################

def _fetch_value(year: int, metric: Literal["average", "period_end"]) -> float:
    """Internal helper: fetch the numeric value for AFS investment securities.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2017)
    metric : {"average", "period_end"}
        Which figure we need.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM afs_investment_securities
        WHERE year = ? AND metric = ?;
        """,
        (year, metric),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data found for year {year} and metric '{metric}'.")
    return float(row[0])

######################################################################
# Public tools exposed to the agent
######################################################################

def get_afs_investment_average(year: int) -> float:
    """Return the *average* balance (in millions) of AFS investment securities for the requested year."""
    return _fetch_value(year, "average")


def get_afs_investment_period_end(year: int) -> float:
    """Return the *period-end* balance (in millions) of AFS investment securities for the requested year."""
    return _fetch_value(year, "period_end")
