import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

"""
tools_augmented.py
==================
High-level helper functions ("tools") that expose carefully chosen slices of
information from the augmented synthetic database built by
`synthetic_db_generator_augmented.py`.

The raw schema is intentionally split across several tables so that an agent
must plan multi-step tool usage to arrive at the final answer.  Direct SQL
access is not provided; every interaction must go through one of the
functions below.
"""

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# internal helper ------------------------------------------------------------
# ---------------------------------------------------------------------------

def _get_conn():
    """Return a *fresh* sqlite3 connection to the finance DB."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# TOOL 1 ---------------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_reinsurance_agreements(year: Optional[int] = None,
                                collateralized: Optional[bool] = None) -> List[Dict]:
    """Return basic information about reinsurance agreements.

    Parameters
    ----------
    year : int, optional
        If provided, only agreements whose `agreement_date` falls within the
        given calendar year are returned.
    collateralized : bool, optional
        If provided, restricts the result set to (non-)collateralized
        contracts (`is_collateralized` column).

    Returns
    -------
    List[Dict]
        Each dict has keys: id, agreement_date, agreement_name.
    """
    conn = _get_conn()
    cur = conn.cursor()

    query = "SELECT id, agreement_date, agreement_name FROM reinsurance_agreements WHERE 1 = 1"
    params: List = []
    if year is not None:
        query += " AND strftime('%Y', agreement_date) = ?"
        params.append(str(year))
    if collateralized is not None:
        query += " AND is_collateralized = ?"
        params.append(1 if collateralized else 0)

    query += " ORDER BY agreement_date, id"

    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    return [
        {"id": _id, "agreement_date": date_str, "agreement_name": name}
        for _id, date_str, name in rows
    ]


# ---------------------------------------------------------------------------
# TOOL 2 ---------------------------------------------------------------------
# ---------------------------------------------------------------------------

def get_agreement_perils(agreement_id: int) -> List[str]:
    """Return a list of peril types covered by a particular agreement."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT peril_type
        FROM agreement_perils
        WHERE agreement_id = ?
        ORDER BY peril_type
        """,
        (agreement_id,),
    )
    perils = [row[0] for row in cur.fetchall()]
    conn.close()
    return perils


# ---------------------------------------------------------------------------
# TOOL 3 ---------------------------------------------------------------------
# ---------------------------------------------------------------------------

def get_agreement_total_coverage_thousand(agreement_id: int) -> int:
    """Return the *total* coverage (in thousands of USD) for the given
    agreement.  If the contract has multiple layers the amounts are summed
    internally so that callers receive a single integer value.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(coverage_thousand)
        FROM coverage_layers
        WHERE agreement_id = ?
        """,
        (agreement_id,),
    )
    total = cur.fetchone()[0] or 0
    conn.close()
    return int(total)


# ---------------------------------------------------------------------------
# TOOL 4 (auxiliary / potential distraction) ---------------------------------
# ---------------------------------------------------------------------------

def list_regions_covered_by_agreement(agreement_id: int) -> List[str]:
    """Return the geographic regions covered by a particular agreement.
    This tool is *not* required for the canonical solution but is exposed to
    encourage alternative reasoning paths (or potential rabbit holes).
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT region
        FROM agreement_regions
        WHERE agreement_id = ?
        ORDER BY region
        """,
        (agreement_id,),
    )
    regions = [row[0] for row in cur.fetchall()]
    conn.close()
    return regions


# ---------------------------------------------------------------------------
# TOOL 5 (shortcut – *could* reduce hops but agent may not notice) -----------
# ---------------------------------------------------------------------------

def find_agreements_with_peril(peril: str, year: Optional[int] = None) -> List[int]:
    """Return agreement IDs that cover a specific peril.  Optionally filter by
    calendar year.  This wrapper executes an `IN` sub-query under the hood.
    """
    conn = _get_conn()
    cur = conn.cursor()

    query = (
        "SELECT DISTINCT ra.id "
        "FROM reinsurance_agreements AS ra "
        "JOIN agreement_perils AS ap ON ra.id = ap.agreement_id "
        "WHERE lower(ap.peril_type) = lower(?)"
    )
    params: List = [peril]
    if year is not None:
        query += " AND strftime('%Y', ra.agreement_date) = ?"
        params.append(str(year))

    query += " ORDER BY ra.id"

    cur.execute(query, params)
    ids = [row[0] for row in cur.fetchall()]
    conn.close()
    return ids
