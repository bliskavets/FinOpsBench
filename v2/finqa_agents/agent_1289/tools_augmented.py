"""
Collection of helper tools that allow retrieving different pieces of information
about share issuances stored in the augmented synthetic_finance.db database.

None of these helpers expose raw SQL querying capability – each tool abstracts
 a single well-defined question an agent might want to ask.
All functions are intentionally granular so that answering the target
question requires multiple tool invocations.
"""

import sqlite3
from typing import List, Optional

_DB_PATH = "synthetic_finance.db"


def _connect(db_path: Optional[str] = None):
    """Return a read-only connection to the SQLite database."""
    path = db_path or _DB_PATH
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Basic lookup helpers
# ---------------------------------------------------------------------------

def list_all_plans() -> List[str]:
    """
    Return the list with names of every share-related plan contained in the
    database.
    """
    conn = _connect()
    try:
        cur = conn.execute("SELECT name FROM plans ORDER BY name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_plan_id_by_name(plan_name: str) -> int:
    """
    Return the internal identifier (plan_id) that corresponds to the provided
    plan name.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT plan_id FROM plans WHERE name = ? COLLATE NOCASE;", (plan_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown plan name: {plan_name}")
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Issuance-level helpers
# ---------------------------------------------------------------------------

def get_issuance_event_ids(year: int, plan_id: int) -> List[int]:
    """
    Return a list with the identifiers of every issuance event that belongs to
    the specified plan and occurred in the given calendar year.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT issuance_id
            FROM issuance_events
            WHERE plan_id = ?
              AND substr(event_date, 1, 4) = ?
            ORDER BY event_date;
            """,
            (plan_id, str(year)),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_shares_issued(issuance_id: int) -> int:
    """
    For a particular issuance event (identified by issuance_id) return the
    number of shares that were issued.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT shares_issued FROM issuance_events WHERE issuance_id = ?;",
            (issuance_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Issuance event not found: {issuance_id}")
        return row[0]
    finally:
        conn.close()


def get_weighted_avg_price(issuance_id: int) -> Optional[float]:
    """
    Return the weighted-average price per share (USD) for the given issuance
    event.  If such a price is not recorded the function returns None.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT price FROM issuance_prices
            WHERE issuance_id = ?
              AND price_type = 'weighted_avg'
            LIMIT 1;
            """,
            (issuance_id,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def get_closing_price(issuance_id: int) -> Optional[float]:
    """
    Return the closing market price that was stored for the issuance event. May
    return None when the piece of information is absent.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT price FROM issuance_prices
            WHERE issuance_id = ?
              AND price_type = 'closing_price'
            LIMIT 1;
            """,
            (issuance_id,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def estimate_cash_for_issuance_using_weighted_price(issuance_id: int) -> float:
    """
    Compute (shares * weighted_avg_price) for the given issuance event.
    Raises when the weighted-average price is missing because using any other
    price would introduce inaccuracy.
    """
    shares = get_shares_issued(issuance_id)
    wap = get_weighted_avg_price(issuance_id)
    if wap is None:
        raise ValueError(
            "Weighted-average price not available for issuance "
            f"{issuance_id}"
        )
    return shares * wap


# ---------------------------------------------------------------------------
# Convenience utilities
# ---------------------------------------------------------------------------

def convert_to_millions(amount_dollars: float) -> float:
    """
    Convert a dollar amount to millions, rounded to one decimal place.
    """
    return round(amount_dollars / 1_000_000, 1)


# ---------------------------------------------------------------------------
# Potentially misleading high-level helper (trap)
# ---------------------------------------------------------------------------

def get_yearly_summary_cash(year: int, plan_name: str) -> Optional[float]:
    """
    Return the pre-calculated 'est_cash_millions' figure stored in the
    yearly_summary table for the given year and plan.
    NOTE: The table is incomplete and may not contain every plan-year pair.
    """
    plan_id = get_plan_id_by_name(plan_name)
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT est_cash_millions
            FROM yearly_summary
            WHERE year = ?
              AND plan_id = ?;
            """,
            (year, plan_id),
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()