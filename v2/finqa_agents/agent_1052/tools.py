import sqlite3
from pathlib import Path
from typing import List, Dict

# ---------------------------------------------------------------------------
# tools.py – helper abstractions on top of the SQLite finance database
# ---------------------------------------------------------------------------
# The agent will NOT receive direct access to the database.  Instead it will
# have to rely on the following functions ("tools") to extract the
# information required to answer the question.
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_conn():
    """Return a fresh sqlite3 connection to the synthetic database."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def list_reinsurance_agreements() -> List[Dict]:
    """List every collateralized reinsurance agreement held by the company.

    Returns a list of dictionaries, each with:
        id                -> integer (agreement identifier)
        agreement_date    -> string in format YYYY-MM-DD
        description       -> free-text description of the contract
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, agreement_date, description
        FROM collateralized_reinsurance_agreements
        ORDER BY agreement_date
        """
    )
    rows = cur.fetchall()
    conn.close()

    result = []
    for _id, date_str, desc in rows:
        result.append({"id": _id, "agreement_date": date_str, "description": desc})
    return result


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_agreement_coverage_thousand(agreement_id: int) -> int:
    """Given an agreement id returned by `list_reinsurance_agreements`,
    return the coverage amount (in thousands of USD) for that specific
    contract.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT coverage_thousand
        FROM collateralized_reinsurance_agreements
        WHERE id = ?
        """,
        (agreement_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No agreement found with id={agreement_id}")
    return int(row[0])


# ---------------------------------------------------------------------------
# TOOL 3 (utility)
# ---------------------------------------------------------------------------

def filter_agreements_by_year(year: int) -> List[int]:
    """Return a list of agreement ids whose agreement_date falls within the
    specified calendar year (e.g., 2014).  This is a convenience wrapper that
    may save an agent one step if it decides to use it, but the same
    functionality can be replicated by combining TOOL 1 + its own logic.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id
        FROM collateralized_reinsurance_agreements
        WHERE strftime('%Y', agreement_date) = ?
        ORDER BY id
        """,
        (str(year),),
    )
    ids = [row[0] for row in cur.fetchall()]
    conn.close()
    return ids
