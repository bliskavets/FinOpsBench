import sqlite3
from typing import List, Optional, Tuple, Dict

"""
Extended toolset for the augmented synthetic finance database created by
`synthetic_db_generator_augmented.py`.

The schema these tools target:
    Companies(id, name, ticker)
    Events(id, company_id, event_type, event_date)
    DividendAmounts(event_id, component_type, amount, unit)

The tools below purposefully expose *small*, *composable* pieces of logic so
that solving the task requires several hops:
    1. Resolve a company name → company_id
    2. Resolve the relevant dividend declaration date → event_id
    3. Fetch PER-SHARE and TOTAL monetary figures (with their units)
    4. Optionally convert units
    5. Compute the implied share count (in millions)

Several distraction / auxiliary tools are sprinkled in – they are correct but
not needed for the final answer, increasing the search space for an agentic
solver.
"""

DB_PATH = "synthetic_finance.db"  # default – may be overridden via env var

###############################################################################
# Internal helper (NOT exposed)
###############################################################################

def _get_connection(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# Public tools
###############################################################################

def get_company_id(company_name: str) -> Optional[int]:
    """Translate a human company name into its internal numeric ID."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT id FROM Companies WHERE name = ?;", (company_name,)
        )
        row = cur.fetchone()
        return row["id"] if row else None
    finally:
        conn.close()


def list_company_events(company_id: int, event_type: Optional[str] = None) -> List[Dict]:
    """Return a chronologically-sorted list of events (id & date) for a company.

    If *event_type* is provided, the list is filtered to that type (e.g.
    "DIVIDEND_DECLARATION", "EARNINGS_RELEASE").
    """
    conn = _get_connection()
    try:
        if event_type is None:
            cur = conn.execute(
                "SELECT id, event_type, event_date FROM Events WHERE company_id = ? "
                "ORDER BY event_date;",
                (company_id,),
            )
        else:
            cur = conn.execute(
                "SELECT id, event_type, event_date FROM Events "
                "WHERE company_id = ? AND event_type = ? ORDER BY event_date;",
                (company_id, event_type),
            )
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def get_event_id_by_date(company_id: int, event_date: str, event_type: str = "DIVIDEND_DECLARATION") -> Optional[int]:
    """Return the *id* of an event that exactly matches (company, date, type)."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT id FROM Events WHERE company_id = ? AND event_date = ? AND event_type = ?;",
            (company_id, event_date, event_type),
        )
        row = cur.fetchone()
        return row["id"] if row else None
    finally:
        conn.close()


def get_dividend_component(event_id: int, component_type: str) -> Optional[Tuple[float, str]]:
    """Fetch the numerical amount *and* its unit for a dividend component.

    component_type must be one of {"PER_SHARE", "TOTAL"}.
    Returns (amount, unit) or None if not found.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT amount, unit FROM DividendAmounts WHERE event_id = ? AND component_type = ?;",
            (event_id, component_type),
        )
        row = cur.fetchone()
        if row:
            return float(row["amount"]), row["unit"]
        return None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Convenience numerical helpers (non-DB)
# ---------------------------------------------------------------------------

_UNIT_MULTIPLIER = {
    "USD": 1.0,
    "USD_THOUSANDS": 1_000.0,
    "USD_MILLIONS": 1_000_000.0,
}

def convert_amount(amount: float, unit: str, target_unit: str = "USD") -> float:
    """Convert *amount* from *unit* to *target_unit* (supports USD multiples)."""
    if unit not in _UNIT_MULTIPLIER or target_unit not in _UNIT_MULTIPLIER:
        raise ValueError("Unsupported currency unit for conversion")
    # Convert to base USD first, then to target
    usd = amount * _UNIT_MULTIPLIER[unit]
    return usd / _UNIT_MULTIPLIER[target_unit]


def compute_share_count_millions(total_usd: float, per_share_usd: float) -> float:
    """Return share count expressed in *millions* of shares given USD figures."""
    if per_share_usd == 0:
        raise ZeroDivisionError("Per-share amount cannot be zero")
    shares = total_usd / per_share_usd  # absolute number of shares
    return shares / 1_000_000  # -> millions

# ---------------------------------------------------------------------------
# Distractor utilities (not required to answer the task but visible to agent)
# ---------------------------------------------------------------------------

def list_company_tickers() -> List[Tuple[int, str, str]]:
    """Return (company_id, name, ticker) for **all** companies in the DB."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT id, name, ticker FROM Companies ORDER BY name;")
        return [tuple(row) for row in cur.fetchall()]
    finally:
        conn.close()


def latest_dividend_per_share(company_id: int) -> Optional[float]:
    """Return the most recent PER_SHARE dividend amount for *company_id* (USD)."""
    events = list_company_events(company_id, "DIVIDEND_DECLARATION")
    if not events:
        return None
    latest_event_id = events[-1]["id"]
    comp = get_dividend_component(latest_event_id, "PER_SHARE")
    return comp[0] if comp else None
