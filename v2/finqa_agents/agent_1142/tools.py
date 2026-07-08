import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator


def _run_query(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    """Internal helper – runs a read-only query and returns a list of rows."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def list_reinsurance_agreements_for_year(year: int) -> List[Dict[str, Any]]:
    """
    Return **all** reinsurance agreements that were signed in the specified
    calendar year.

    Arguments
    ---------
    year : int
        Four-digit year (e.g., 2014)

    Returns
    -------
    List[Dict]
        Each dict contains: ``id`` (int), ``agreement_date`` (str in YYYY-MM-DD),
        ``coverage_thousand`` (int) and ``description`` (str).
    """
    rows = _run_query(
        """
        SELECT id, agreement_date, coverage_thousand, description
        FROM reinsurance_agreements
        WHERE strftime('%Y', agreement_date) = ?
        ORDER BY agreement_date, id
        """,
        (str(year),),
    )
    # Convert sqlite Row objects to plain dicts so they are JSON serialisable and
    # can travel through the tool-calling interface untouched.
    return [dict(r) for r in rows]


def total_coverage_from_agreements(agreements: List[Dict[str, Any]]) -> int:
    """
    Calculate the *total* amount of reinsurance coverage (in thousands) that is
    represented by the provided list of agreement records.

    The function expects the *exact* objects returned by
    ``list_reinsurance_agreements_for_year`` but, in practice, any list of
    dictionaries that contain the key ``coverage_thousand`` will work.
    """
    return sum(ag["coverage_thousand"] for ag in agreements)
