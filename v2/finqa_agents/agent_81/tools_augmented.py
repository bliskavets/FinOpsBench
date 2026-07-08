import sqlite3
from typing import List, Dict, Optional, Union

# ---------------------------------------------------------------------------
# Connection helpers (private)
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"  # default path – can be overridden in tests

def _get_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return an SQLite connection with row-dict factory enabled (read-only).

    The caller *must* close the connection (use try/finally or context-manager).
    """
    path = db_path or _DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------------------------------------------------------
# Core valuation-allowance tools (the useful ones for answering the question)
# ---------------------------------------------------------------------------


def get_opening_balance(year: int, *, db_path: Optional[str] = None) -> int:
    """Return the valuation-allowance opening balance for 1-Jan of *year*.

    Example:
        >>> get_opening_balance(2010)
        25621
    """
    date_key = f"{year:04d}-01-01"
    conn = _get_conn(db_path)
    try:
        cur = conn.execute(
            "SELECT balance FROM valuation_allowance_base WHERE as_of_date = ?", (date_key,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No opening balance recorded for {year}")
        return int(row["balance"])
    finally:
        conn.close()


def list_valuation_events(
    start_date: str,
    end_date: str,
    *,
    category: Optional[str] = None,
    db_path: Optional[str] = None,
) -> List[Dict[str, Union[str, int]]]:
    """Return a list of valuation-allowance *events* falling inside the date interval.

    Args:
        start_date: inclusive lower bound (YYYY-MM-DD)
        end_date:   inclusive upper bound (YYYY-MM-DD)
        category:   if provided, filter by the exact category value (e.g. "INCREASE")

    The returned list consists of dict rows with keys: id, event_date, amount,
    description, category.
    """
    clauses = ["event_date >= ?", "event_date <= ?"]
    params: List[Union[str, int]] = [start_date, end_date]
    if category:
        clauses.append("category = ?")
        params.append(category)

    sql = "SELECT * FROM valuation_allowance_event WHERE " + " AND ".join(clauses)

    conn = _get_conn(db_path)
    try:
        cur = conn.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()]
        return rows
    finally:
        conn.close()


def sum_event_amounts(
    start_date: str,
    end_date: str,
    *,
    category: Optional[str] = None,
    db_path: Optional[str] = None,
) -> int:
    """Return the *net* amount of valuation-allowance events in the period.

    If *category* is supplied (e.g. "INCREASE" / "DECREASE") only those events
    are included in the total.
    """
    events = list_valuation_events(start_date, end_date, category=category, db_path=db_path)
    return sum(e["amount"] for e in events)

# ---------------------------------------------------------------------------
# Generic finance helpers (used by the plan to compute the final answer)
# ---------------------------------------------------------------------------

def calculate_percentage_change(start_value: int, end_value: int) -> float:
    """Return percentage change from start_value to end_value (can be negative)."""
    if start_value == 0:
        raise ZeroDivisionError("Start value cannot be zero when computing % change")
    return (end_value - start_value) / start_value * 100.0


def format_percentage(value: float, *, decimals: int = 1) -> str:
    """Format percentage with given decimals & a trailing %. Always keeps sign."""
    rounded = round(value, decimals)
    return f"{rounded}%"

# ---------------------------------------------------------------------------
# Distractor utilities (irrelevant for current question – may mislead models)
# ---------------------------------------------------------------------------

def get_pension_asset_value(date: str, asset_class: str, *, db_path: Optional[str] = None) -> float:
    """Return the market value of *asset_class* in the pension pool on *date*."""
    conn = _get_conn(db_path)
    try:
        cur = conn.execute(
            "SELECT value FROM pension_assets WHERE snap_date = ? AND asset_class = ?",
            (date, asset_class),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No pension-asset record for the given parameters")
        return float(row["value"])
    finally:
        conn.close()


def get_market_index_close(date: str, index_name: str, *, db_path: Optional[str] = None) -> float:
    """Return the closing price for *index_name* on *date* (distractor)."""
    conn = _get_conn(db_path)
    try:
        cur = conn.execute(
            "SELECT close FROM market_indices WHERE idx_date = ? AND index_name = ?",
            (date, index_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No market-index data for given date/index")
        return float(row["close"])
    finally:
        conn.close()