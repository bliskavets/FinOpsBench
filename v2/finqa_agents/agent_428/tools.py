import sqlite3
from pathlib import Path
from typing import List, Union

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###########################################################################
# Internal helpers (NOT exposed as tools)                                 #
###########################################################################

def _get_connection():
    """Return a connection to the synthetic finance database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} does not exist. Run synthetic_db_generator.py first."
        )
    return sqlite3.connect(str(DB_PATH))

###########################################################################
# Exposed tools                                                            #
###########################################################################

def list_available_snapshot_dates() -> List[str]:
    """
    Return a list of all dates for which a home-equity portfolio snapshot
    is available in the data set. Dates are ISO-formatted strings, e.g.
    "2015-12-31".
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT snapshot_date FROM portfolio_snapshots ORDER BY snapshot_date;")
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def get_total_home_equity_portfolio(snapshot_date: str) -> Union[float, None]:
    """
    Given a snapshot date (ISO string), return Citi's total home-equity loan
    portfolio outstanding on that date, expressed in billions of dollars.
    If no data is available for the requested date, None is returned.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_billion FROM portfolio_snapshots WHERE snapshot_date = ?;",
            (snapshot_date,),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()


def get_heloc_component(snapshot_date: str) -> Union[float, None]:
    """
    Given a snapshot date (ISO string), return the portion of the
    home-equity portfolio that corresponds to loans extended under home
    equity lines of credit (HELOCs), expressed in billions of dollars.
    If the date is not found, None is returned.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT heloc_billion FROM portfolio_snapshots WHERE snapshot_date = ?;",
            (snapshot_date,),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()

###########################################################################
# All public symbols                                                       #
###########################################################################

__all__ = [
    "list_available_snapshot_dates",
    "get_total_home_equity_portfolio",
    "get_heloc_component",
]