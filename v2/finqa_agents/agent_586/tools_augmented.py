"""tools_augmented.py – A richer, higher-level API over the augmented
synthetic finance database produced by `synthetic_db_generator_augmented.py`.

The tools intentionally expose only BUSINESS concepts (facilities, metrics,
uses-of-proceeds, etc.) and *never* raw SQL.  They are designed so that an
LLM-agent must chain several calls to reach the final answer.

All numbers are expressed in **millions of U.S. dollars** unless stated
otherwise.
"""

from typing import List, Dict
import sqlite3
import re

DB_PATH = "synthetic_finance.db"  # Expected location of the database file

################################################################################
#                               Internals                                      #
################################################################################

def _open_db():
    """Open the SQLite DB in read-only mode (immutable)."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)

################################################################################
#                               Core tools                                     #
################################################################################

def search_facilities(keyword: str) -> List[Dict]:
    """Return basic information on facilities whose *name* contains `keyword`.

    Parameters
    ----------
    keyword: str
        Case-insensitive substring to look for.

    Returns
    -------
    List of dicts with keys: id, facility_name, closing_date, credit_type
    """
    conn = _open_db()
    try:
        cur = conn.execute(
            """
            SELECT id, facility_name, closing_date, credit_type
            FROM facilities
            WHERE LOWER(facility_name) LIKE LOWER(?)
            ORDER BY closing_date
            """,
            (f"%{keyword}%",),
        )
        return [
            {
                "id": r[0],
                "facility_name": r[1],
                "closing_date": r[2],
                "credit_type": r[3],
            }
            for r in cur.fetchall()
        ]
    finally:
        conn.close()


def get_facility_metric(facility_id: int, metric_name: str) -> float:
    """Fetch a *single* metric value for a facility (e.g. `net_proceeds`)."""
    conn = _open_db()
    try:
        cur = conn.execute(
            """SELECT metric_value_mn
               FROM facility_metrics
               WHERE facility_id = ? AND metric_name = ?""",
            (facility_id, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric_name}' not found for facility id {facility_id}"
            )
        return float(row[0])
    finally:
        conn.close()


def list_use_of_proceeds(facility_id: int) -> List[Dict]:
    """Return *all* use-of-proceeds rows for a facility.

    Each dict has keys: category, amount_mn
    """
    conn = _open_db()
    try:
        cur = conn.execute(
            """SELECT category, amount_mn
               FROM use_of_proceeds
               WHERE facility_id = ?""",
            (facility_id,),
        )
        return [
            {"category": r[0], "amount_mn": float(r[1])} for r in cur.fetchall()
        ]
    finally:
        conn.close()


def sum_use_by_category_keyword(facility_id: int, keyword: str) -> float:
    """Return total amount whose *category* contains `keyword` (case-insensitive)."""
    pattern = re.compile(re.escape(keyword), flags=re.IGNORECASE)
    uses = list_use_of_proceeds(facility_id)
    return sum(u["amount_mn"] for u in uses if pattern.search(u["category"]))


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Helper to compute `part / whole * 100` rounded to `decimals`."""
    if whole == 0:
        raise ValueError("'whole' cannot be zero when calculating a percentage")
    return round((part / whole) * 100, decimals)

################################################################################
#                           Supplementary tools                                #
################################################################################

def get_net_proceeds(facility_id: int) -> float:
    """Convenience wrapper around `get_facility_metric(..., 'net_proceeds')`."""
    return get_facility_metric(facility_id, "net_proceeds")


def get_leverage_ratio(facility_id: int) -> float:
    """Return leverage_ratio metric if present (may raise if missing)."""
    return get_facility_metric(facility_id, "leverage_ratio")


def facility_overview(facility_id: int) -> Dict:
    """Aggregate *static* data (name, date, credit_type) for a facility."""
    conn = _open_db()
    try:
        cur = conn.execute(
            """SELECT facility_name, closing_date, credit_type
               FROM facilities
               WHERE id = ?""",
            (facility_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Facility id {facility_id} not found")
        return {
            "facility_name": row[0],
            "closing_date": row[1],
            "credit_type": row[2],
        }
    finally:
        conn.close()

################################################################################
#                        (Potential) red-herring tools                         #
################################################################################

def estimate_interest_savings(facility_id: int, assumed_spread: float) -> float:
    """*Toy* utility that pretends to estimate interest savings – not needed for the
    main question, included to increase the search space.
    The implementation is arbitrary but deterministic.
    """
    net = get_net_proceeds(facility_id)
    return round(net * assumed_spread * 0.01, 2)
