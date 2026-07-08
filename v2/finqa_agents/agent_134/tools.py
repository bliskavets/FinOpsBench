import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"

def _get_connection():
    """Helper to obtain a read-only connection to the synthetic finance DB."""
    # In SQLite, read-only mode can be emulated by disabling commit
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_issuance_ids_for_issuer(issuer: str) -> List[int]:
    """Return a list of issuance record IDs for the specified issuer.

    Example use-case: Discover every note issuance performed by a given
    entity (e.g., "Kilimanjaro") without revealing any further details yet.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM note_issuances
            WHERE LOWER(issuer) = LOWER(?)
            ORDER BY issue_date
            """,
            (issuer,),
        )
        return [row[0] for row in cur.fetchall()]

def get_issuance_brief(issuance_id: int) -> Dict[str, Any]:
    """Return a lightweight description (date & amount) for a single issuance.

    The dict contains:
        - issue_date ("YYYY-MM-DD")
        - amount_thousand (int)

    This allows the agent to inspect individual records before deciding how
    to aggregate them.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT issue_date, amount_thousand
            FROM note_issuances
            WHERE id = ?
            """,
            (issuance_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No issuance found with id {issuance_id}")
        return {"issue_date": row[0], "amount_thousand": row[1]}

def filter_ids_by_year_range(issuance_ids: List[int], start_year: int, end_year: int) -> List[int]:
    """Filter a list of issuance IDs, keeping only those with issue_date between
    start_year and end_year inclusive.
    """
    retained = []
    for iid in issuance_ids:
        info = get_issuance_brief(iid)
        year = int(info["issue_date"].split("-")[0])
        if start_year <= year <= end_year:
            retained.append(iid)
    return retained

def sum_amounts_thousand(issuance_ids: List[int]) -> int:
    """Return the sum of `amount_thousand` for the provided issuance IDs."""
    if not issuance_ids:
        return 0
    with _get_connection() as conn:
        cur = conn.cursor()
        placeholder = ",".join(["?"] * len(issuance_ids))
        cur.execute(
            f"SELECT SUM(amount_thousand) FROM note_issuances WHERE id IN ({placeholder})",
            issuance_ids,
        )
        total = cur.fetchone()[0]
        return int(total) if total is not None else 0