import os
import sqlite3
from typing import List, Tuple, Dict

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _open_conn():
    """Helper: open a read-only SQLite connection to the synthetic DB."""
    # The URI trick with mode=ro prevents accidental mutations.
    uri = f"file:{os.path.abspath(DB_PATH)}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools that an agent can call
# ---------------------------------------------------------------------------

def list_rsu_vested_years() -> List[int]:
    """
    Return a list with all calendar years for which the database contains the
    total grant-date fair value of RSUs that vested.
    Example: [2013, 2014, 2015]
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM rsu_vested_fair_values ORDER BY year")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_total_grant_date_fair_value(year: int) -> float:
    """
    Given a calendar year, return the total grant-date fair value (in millions)
    of RSUs that vested in that year.
    Raises ValueError if the year is not present.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_grant_date_fair_value FROM rsu_vested_fair_values WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} not found in rsu_vested_fair_values table.")
    return float(row[0])


def get_rsu_vested_snapshot(years: List[int]) -> Dict[int, float]:
    """
    Convenience helper: return a mapping {year: value} for the requested list of
    years. Years that are not present in the table are silently skipped.
    """
    if not years:
        return {}
    placeholders = ",".join(["?"] * len(years))
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT year, total_grant_date_fair_value FROM rsu_vested_fair_values WHERE year IN ({placeholders})",
            tuple(years),
        )
        rows = cur.fetchall()
    return {int(year): float(value) for year, value in rows}
