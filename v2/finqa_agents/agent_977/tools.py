import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

############################
# RSU-related helper tools #
############################

def _query_single_value(query: str, params: tuple):
    """Internal helper that executes a query and returns the single value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for parameters: " + str(params))
        return row[0]
    finally:
        conn.close()


def get_rsu_fair_value(year: int) -> float:
    """
    Return the weighted-average grant-date fair value of RSU awards (in USD) for the
    specified calendar year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2016, 2017, 2018).

    Returns
    -------
    float
        Fair value for the RSU awards granted in that year.
    """
    return float(_query_single_value(
        "SELECT fair_value FROM rsu_fair_values WHERE year = ?;",
        (year,)
    ))


# ---------------- Optional convenience wrappers ---------------- #

def get_all_rsu_years():
    """Return a list of all years for which RSU data is available (ascending order)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM rsu_fair_values ORDER BY year ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
