import os
import sqlite3
from typing import List, Dict

# The environment variable FIN_DB_PATH may be overridden by the runner.  
# Fallback to the default file name that both DB generators use.
DB_PATH = os.getenv("FIN_DB_PATH", "synthetic_finance.db")

# -----------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# -----------------------------------------------------------------------------

def _open_conn():
    """Return a read-only connection to the augmented finance database."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_single_int(query: str, params: tuple) -> int:
    """Utility that executes *query* expecting a single INTEGER cell result."""
    with _open_conn() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No row returned for query")
        return int(row[0])


# -----------------------------------------------------------------------------
# Public tool functions made available to the agent
# -----------------------------------------------------------------------------

def list_reporting_years() -> List[int]:
    """
    Return an ascending list of all calendar years that appear in the database
    (e.g. [2008, 2009, 2010, 2011]).  This allows the agent to discover which
    periods are stored without knowing them in advance.
    """
    with _open_conn() as conn:
        cur = conn.execute("SELECT yr FROM reporting_year ORDER BY yr ASC;")
        return [int(r[0]) for r in cur.fetchall()]


def get_year_end_case_count(year: int) -> int:
    """
    Fetch the number of outstanding asbestos cases at 31-Dec of the specified
    *year*.

    Parameters
    ----------
    year : int
        Calendar year for which the snapshot should be retrieved.

    Returns
    -------
    int
        Case count as of 31-Dec-<year>.
    """
    # We assume there is exactly one snapshot per year (as created by the DB generator).
    query = (
        """
        SELECT bs.case_count
          FROM balance_snapshot AS bs
          JOIN reporting_year AS r ON r.id = bs.reporting_year_id
         WHERE r.yr = ?
        """
    )
    return _fetch_single_int(query, (year,))


def summarise_year_movements(year: int) -> Dict[str, int]:
    """
    Provide a dictionary mapping movement labels (e.g. "Case adjustments") to
    their signed quantities for the given *year*.  Useful if the agent prefers
    to compute changes using activity lines instead of beginning/ending
    balances.
    """
    query = (
        """
        SELECT movement_label, quantity
          FROM case_movement AS m
          JOIN reporting_year AS r ON r.id = m.reporting_year_id
         WHERE r.yr = ?
        """
    )
    with _open_conn() as conn:
        cur = conn.execute(query, (year,))
        return {lbl: int(qty) for (lbl, qty) in cur.fetchall()}


def calculate_net_change(begin: int, end: int) -> int:
    """Return *end − begin*.  A negative value indicates a decrease."""
    return end - begin

# -----------------------------------------------------------------------------
# Distraction / noise tools (they work, but are not needed for the answer)
# -----------------------------------------------------------------------------

def list_lawsuit_statuses() -> List[str]:
    """Return distinct status values observed in the lawsuit registry table."""
    with _open_conn() as conn:
        cur = conn.execute("SELECT DISTINCT status FROM lawsuit_registry ORDER BY status;")
        return [row[0] for row in cur.fetchall()]


def get_lawsuit_count_by_status(status: str) -> int:
    """Return the number of lawsuits whose *status* column matches the argument (case-insensitive)."""
    query = "SELECT COUNT(*) FROM lawsuit_registry WHERE LOWER(status)=LOWER(?);"
    return _fetch_single_int(query, (status,))