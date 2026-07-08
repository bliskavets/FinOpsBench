import sqlite3
from pathlib import Path
from typing import List, Union

DB_PATH = Path("synthetic_finance.db")


def _get_connection():
    """Return a read-only SQLite connection to the synthetic database."""
    # open in read-only mode so tools cannot accidentally modify the DB
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_acquisition_targets() -> List[str]:
    """
    Return a list with the names of all acquisition targets that appear in the
    company's synthetic finance database.  Example output: ["ElderTrust", ...]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT target_name FROM acquisitions ORDER BY target_name")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_acquisition_total_assets(target_name: str) -> Union[float, None]:
    """
    Given the name of an acquisition target, return the total assets acquired
    (in millions of dollars) as recorded at the time of purchase.

    If the target is not found, the function returns None.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_assets_acquired_mil FROM acquisitions WHERE LOWER(target_name)=LOWER(?)",
            (target_name,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_acquisition_total_liabilities(target_name: str) -> Union[float, None]:
    """
    Given the name of an acquisition target, return the total liabilities
    assumed (in millions of dollars) at the time of purchase.

    If the target is not found, the function returns None.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_liabilities_mil FROM acquisitions WHERE LOWER(target_name)=LOWER(?)",
            (target_name,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])
