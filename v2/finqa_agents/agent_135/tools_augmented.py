"""tools_augmented.py – Extended toolset for the augmented synthetic finance DB.
The goal is to expose ONLY high-level, semantically meaningful helpers; no raw
SQL access is offered to the agent.  The functions below are sufficient (and a
bit more than necessary) for an agent to compute the answer to the evaluation
question while still requiring multi-hop reasoning.
"""

import sqlite3
from functools import lru_cache
from typing import List, Tuple, Dict, Any, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed via __all__)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a new read-only connection to our SQLite database."""
    # isolation_level=None → autocommit, perfectly fine for read-only usage
    return sqlite3.connect(DB_PATH, isolation_level=None)

# ---------------------------------------------------------------------------
# Generic discovery helpers                                                     
# ---------------------------------------------------------------------------

def list_available_segments() -> List[str]:
    """Return the list of all segment names that exist in the database."""
    with _get_connection() as con:
        rows = con.execute("SELECT name FROM segments ORDER BY name").fetchall()
        return [r[0] for r in rows]

@lru_cache(maxsize=None)
def get_segment_id(segment_name: str) -> Optional[int]:
    """Translate a human-readable segment name into the internal numeric ID."""
    with _get_connection() as con:
        row = con.execute("SELECT id FROM segments WHERE name = ?", (segment_name,)).fetchone()
        return row[0] if row else None

# ---------------------------------------------------------------------------
# 1) Narrative data                                                             
# ---------------------------------------------------------------------------

def get_narrative_growth_percent(segment_name: str, start_year: int, end_year: int) -> Optional[float]:
    """Return the growth percentage mentioned in the narrative for the given period.

    Example: 7.0 for "+7 %".  If no narrative entry exists the function returns
    None.
    """
    seg_id = get_segment_id(segment_name)
    if seg_id is None:
        return None
    with _get_connection() as con:
        row = con.execute(
            """
            SELECT growth_percent
              FROM narrative_growth
             WHERE segment_id = ? AND year_from = ? AND year_to = ?
            """,
            (seg_id, start_year, end_year),
        ).fetchone()
        return row[0] if row else None

# ---------------------------------------------------------------------------
# 2) Currency utilities                                                         
# ---------------------------------------------------------------------------

def get_supported_currencies() -> List[str]:
    """Return all ISO currency codes present in the DB (e.g. ["EUR", "USD"])."""
    with _get_connection() as con:
        rows = con.execute("SELECT code FROM currencies ORDER BY code").fetchall()
        return [r[0] for r in rows]

@lru_cache(maxsize=None)
def get_usd_conversion_rate(currency_code: str, year: int) -> Optional[float]:
    """Return the average USD per 1 unit rate for the given currency and year."""
    with _get_connection() as con:
        row = con.execute(
            """SELECT usd_per_unit FROM currency_rates WHERE currency_code = ? AND year = ?""",
            (currency_code, year),
        ).fetchone()
        return row[0] if row else None

# ---------------------------------------------------------------------------
# 3) Sales transactions                                                         
# ---------------------------------------------------------------------------

def get_sales_transactions(segment_name: str, year: int) -> List[Tuple[int, str, float]]:
    """Return all quarterly sales transactions for a segment & year.

    Each tuple in the returned list is:
        (quarter, currency_code, amount_in_currency)
    Amounts are stored exactly as in the DB (i.e. *not* converted to USD).
    """
    seg_id = get_segment_id(segment_name)
    if seg_id is None:
        return []
    with _get_connection() as con:
        rows = con.execute(
            """
            SELECT quarter, currency_code, amount
              FROM sales_transactions
             WHERE segment_id = ? AND year = ?
             ORDER BY quarter, id
            """,
            (seg_id, year),
        ).fetchall()
        return [(q, cur, amt) for (q, cur, amt) in rows]

# ---------------------------------------------------------------------------
# 4) Higher-level convenience (still keeps reasoning multi-hop)                
# ---------------------------------------------------------------------------

def sum_transactions_usd(transactions: List[Tuple[int, str, float]], year: int) -> float:
    """Helper that converts and sums a list of (q, cur, amt) into a USD total."""
    total_usd = 0.0
    for _q, cur, amt in transactions:
        rate = get_usd_conversion_rate(cur, year)
        if rate is None:
            raise RuntimeError(f"Missing FX rate for {cur} in {year}.")
        total_usd += amt * rate
    return round(total_usd, 2)

# Expose only the functions intentionally callable by an agent
__all__ = [
    "list_available_segments",
    "get_segment_id",
    "get_narrative_growth_percent",
    "get_supported_currencies",
    "get_usd_conversion_rate",
    "get_sales_transactions",
    "sum_transactions_usd",
]