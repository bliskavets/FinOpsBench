import os
import sqlite3
from datetime import datetime
from typing import List, Optional

# ---------------------------------------------------------------------------
#  Connection helper
# ---------------------------------------------------------------------------
#  The DB file can be overridden via the environment variable so that the
#  evaluation harness can point the tools to any location it likes.
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
#                               CORE   TOOLS                                  #
###############################################################################

def get_company_id_by_name(company_name: str) -> Optional[int]:
    """Return the primary-key *id* of the company whose *name* matches exactly.

    If the company is not found, the function returns ``None``.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            "SELECT id FROM companies WHERE name = ? COLLATE NOCASE", (company_name,)
        )
        row = cur.fetchone()
        return int(row[0]) if row else None
    finally:
        conn.close()


def list_event_ids(
    *,
    company_id: int,
    category: str,
    start_date: str,
    end_date: str,
) -> List[int]:
    """Return IDs of events for *company_id* whose category equals *category*
    *and* whose ``event_date`` is in the inclusive *[start_date, end_date]* range.

    Parameters
    ----------
    company_id : int
        Primary-key from the ``companies`` table.
    category : str
        Human-readable category label such as ``"issuance"`` or ``"repurchase"``.
    start_date / end_date : str (YYYY-MM-DD)
        Date range boundaries, inclusive.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """
            SELECT e.id
            FROM events AS e
            JOIN event_categories AS c ON c.id = e.category_id
            WHERE e.company_id = ?
              AND c.category = ?
              AND e.event_date BETWEEN ? AND ?
            """,
            (company_id, category, start_date, end_date),
        )
        rows = cur.fetchall()
        return [int(r[0]) for r in rows]
    finally:
        conn.close()


def get_issuance_shares(event_ids: List[int]) -> List[int]:
    """Given a list of *event_ids* (which should correspond to *issuance*
    category events), return the integer ``shares`` values stored in
    ``issuance_details``.
    """
    if not event_ids:
        return []

    placeholders = ",".join("?" for _ in event_ids)
    query = f"SELECT shares FROM issuance_details WHERE event_id IN ({placeholders})"

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, event_ids)
        rows = cur.fetchall()
        return [int(r[0]) for r in rows]
    finally:
        conn.close()


def aggregate_shares(numbers: List[int]) -> int:
    """Simple helper that sums a list of *numbers*.

    We expose it as a distinct tool so that an agent needs an extra hop to
    perform arithmetic aggregation instead of relying on the model's own math.
    """
    return sum(numbers)

###############################################################################
#                              DISTRACTOR TOOLS                               #
###############################################################################
#  The following utilities are *not* required to obtain the final answer but
#  they look plausibly useful and therefore increase the search space for the
#  agent.                                                                    #
###############################################################################

def get_dividend_event_ids(company_name: str, year: int) -> List[int]:
    """Return IDs of ``dividend`` events for *company_name* within *year*.

    This tool is irrelevant for the target question yet tempting for the
    unwary agent.
    """
    company_id = get_company_id_by_name(company_name)
    if company_id is None:
        return []
    start = f"{year}-01-01"
    end = f"{year}-12-31"
    return list_event_ids(company_id=company_id, category="dividend", start_date=start, end_date=end)


def get_repurchase_amounts(company_name: str, year: int) -> List[int]:
    """Return *dummy* share counts for repurchase events (noise)."""
    company_id = get_company_id_by_name(company_name)
    if company_id is None:
        return []
    ids = list_event_ids(
        company_id=company_id,
        category="repurchase",
        start_date=f"{year}-01-01",
        end_date=f"{year}-12-31",
    )
    if not ids:
        return []
    placeholders = ",".join("?" for _ in ids)
    query = f"SELECT shares FROM issuance_details WHERE event_id IN ({placeholders})"
    # Note: Most repurchase events have *no* entry in issuance_details, so rows
    # may be empty – yet that’s fine for a distractor.
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, ids)
        rows = cur.fetchall()
        return [int(r[0]) for r in rows]
    finally:
        conn.close()