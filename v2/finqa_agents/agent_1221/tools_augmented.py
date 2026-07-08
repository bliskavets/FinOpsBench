"""tools_augmented.py – augmented tool-layer for the synthetic finance DB
--------------------------------------------------------------------
These higher-level helper functions wrap the **augmented** relational
schema that is produced by *synthetic_db_generator_augmented.py*.
The functions purposefully expose only small, composable pieces of
information so that answering the target question requires chaining
several tool calls (multiple hops).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _fetch_one(query: str, params: Tuple[Any, ...]) -> Optional[Tuple]:
    """Run *query* expecting **one** row; return the row tuple or ``None``."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row  # name-based access if needed
    try:
        cur = conn.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetch_all(query: str, params: Tuple[Any, ...]) -> List[Tuple]:
    """Return *all* rows produced by *query*."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tool functions exposed to an agent
# ---------------------------------------------------------------------------

def find_period_id_by_exact_name(period_name: str) -> int:
    """Return the primary-key id of the period whose *period_name* matches exactly.

    Example input: ``"october 2010"`` or ``"total fourth quarter 2010"``.
    Raises ``ValueError`` if the period does not exist or duplicates are found.
    """
    rows = _fetch_all(
        """
        SELECT id FROM periods
        WHERE lower(trim(period_name)) = lower(trim(?))
        """,
        (period_name,),
    )
    if len(rows) == 0:
        raise ValueError(f"No period named '{period_name}' found.")
    if len(rows) > 1:
        raise ValueError(f"Period name '{period_name}' is ambiguous (duplicates found).")
    return rows[0][0]


def get_monthly_period_ids_for_quarter(year: int, quarter_label: str) -> List[int]:
    """Return the *period_ids* for the three months that form the specified quarter.

    quarter_label must be one of "first", "second", "third", "fourth".
    The list is returned in chronological order (month_number ascending).
    """
    rows = _fetch_all(
        """
        SELECT id
        FROM   periods
        WHERE  period_type = 'monthly'
               AND year = ?
               AND quarter_label = ?
        ORDER BY month_number ASC
        """,
        (year, quarter_label),
    )
    return [r[0] for r in rows]


def get_shares_purchased_by_period_id(period_id: int) -> int:
    """Return ``shares_purchased`` for the given *period_id*."""
    row = _fetch_one(
        """
        SELECT shares_purchased
        FROM   repurchase_stats
        WHERE  period_id = ?
        """,
        (period_id,),
    )
    if row is None:
        raise ValueError(f"No repurchase_stats entry for period_id={period_id}.")
    return row[0]


def sum_shares_for_period_ids(period_ids: List[int]) -> int:
    """Aggregate the share-repurchase numbers for all supplied *period_ids*."""
    if not period_ids:
        return 0
    placeholders = ",".join(["?"] * len(period_ids))
    row = _fetch_one(
        f"""
        SELECT SUM(shares_purchased)
        FROM   repurchase_stats
        WHERE  period_id IN ({placeholders})
        """,
        tuple(period_ids),
    )
    return 0 if row is None or row[0] is None else int(row[0])


def calculate_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Return *part / whole* as a percentage string rounded to *decimals* places."""
    if whole == 0:
        raise ZeroDivisionError("'whole' argument must not be zero.")
    pct = round(part / whole * 100, decimals)
    return f"{pct:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Additional, potentially distracting tools (not required for the core answer)
# ---------------------------------------------------------------------------

def get_average_price_for_period(period_name: str) -> float:
    """Return the *average_price* for the given period name (monthly or quarterly)."""
    pid = find_period_id_by_exact_name(period_name)
    row = _fetch_one(
        """
        SELECT average_price
        FROM   repurchase_stats
        WHERE  period_id = ?
        """,
        (pid,),
    )
    if row is None or row[0] is None:
        raise ValueError("average_price unavailable for given period.")
    return float(row[0])


def list_all_quarterly_period_names(year: int) -> List[str]:
    """Return the text names of all quarterly periods for *year* (decoy helper)."""
    rows = _fetch_all(
        """
        SELECT period_name
        FROM   periods
        WHERE  period_type = 'quarterly' AND year = ?
        ORDER BY id
        """,
        (year,),
    )
    return [r[0] for r in rows]
