import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# tools.py  (initial / non-augmented version)
# -----------------------------------------------------------------------------
# A small collection of helper tools that an agent can call to reason about the
# change in Entergy Louisiana’s net revenue.
# -----------------------------------------------------------------------------
# The tools are purposefully designed to be *abstractions* on top of the raw SQL
# database.  Agents do not get direct SQL access – they only see these
# functions, which constitute the allowed interface to the data.
# -----------------------------------------------------------------------------
# NOTE:  The database file is expected to be named ``synthetic_finance.db`` and
#        to live in the same directory from which the python process is run
#        (this is how ``synthetic_db_generator.py`` stores it by default).
# -----------------------------------------------------------------------------

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _connect():
    """Utility: open a read-only connection to the SQLite database."""
    # `uri=True` allows the immutable flag which protects against accidental
    # writes.  If the file does not exist, an OperationalError will be raised.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# Tool 1: get_net_revenue
# -----------------------------------------------------------------------------

def get_net_revenue(year: int) -> float:
    """Return Entergy Louisiana's net revenue (in millions of USD) for the specified year.

    Parameters
    ----------
    year : int
        The fiscal year for which net revenue is requested (e.g., 2007, 2008).

    Returns
    -------
    float
        The net revenue for the given year, expressed in *millions* of dollars.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT amount FROM net_revenue WHERE year = ?;", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Net revenue for year {year} not found in database.")
        return float(row[0])


# -----------------------------------------------------------------------------
# Tool 2: list_available_net_revenue_years
# -----------------------------------------------------------------------------

def list_available_net_revenue_years() -> list:
    """List all fiscal years for which net revenue data exist in the database."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM net_revenue ORDER BY year;")
        return [int(r[0]) for r in cur.fetchall()]
