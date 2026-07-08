import sqlite3
from typing import List, Dict, Tuple

"""
A richer, higher-level API (toolbox) built on top of the augmented
synthetic_finance.db produced in step 5.
Each function is meant to serve as an atomic *tool call* for an LLM based
agent.  No function reveals raw SQL or the whole schema; instead every tool
presents a narrowly-scoped, human-readable capability.
"""

DB_PATH = "synthetic_finance.db"  # default location used by the generator

# ──────────────────────────────────────────────────────────────────────────────
# Internal helpers (NOT exported as tools)
# ──────────────────────────────────────────────────────────────────────────────

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: Tuple = ()):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s" % query)
    return row

# ──────────────────────────────────────────────────────────────────────────────
# Tools exposed to the agent
# ──────────────────────────────────────────────────────────────────────────────

def list_years_with_repurchase() -> List[int]:
    """Return a sorted list of years for which share-repurchase information is present."""
    rows = _fetch_all(
        """
        SELECT DISTINCT m.year
        FROM share_repurchase sr
        JOIN months m ON m.id = sr.month_id
        ORDER BY m.year
        """
    )
    return [row[0] for row in rows]


def list_quarters_for_year(year: int) -> List[int]:
    """Return the quarters (1-4) that have ANY share-repurchase data for the given year."""
    rows = _fetch_all(
        """
        SELECT DISTINCT m.quarter
        FROM share_repurchase sr
        JOIN months m ON m.id = sr.month_id
        WHERE m.year = ?
        ORDER BY m.quarter
        """,
        (year,),
    )
    return [row[0] for row in rows]


def list_months_in_quarter(year: int, quarter: int) -> List[int]:
    """Return the *month_id* values for all months that belong to the given year & quarter.
    The IDs can be used with other tools (e.g. get_monthly_repurchase_data).
    """
    rows = _fetch_all(
        """
        SELECT id
        FROM months
        WHERE year = ? AND quarter = ?
        ORDER BY month_num
        """,
        (year, quarter),
    )
    return [row[0] for row in rows]


def get_month_name(month_id: int) -> str:
    """Translate a month_id (opaque to the agent) into a human-readable month name."""
    return _fetch_one("SELECT month_name FROM months WHERE id = ?", (month_id,))[0]


def get_monthly_repurchase_data(month_id: int) -> Dict[str, float]:
    """Return a dictionary with keys: 'shares' (int) and 'average_price' (float, USD)
    for the requested month.  Raises if the month has no repurchase data.
    """
    row = _fetch_one(
        """
        SELECT shares_purchased, average_price
        FROM share_repurchase
        WHERE month_id = ?
        """,
        (month_id,),
    )
    return {"shares": int(row[0]), "average_price": float(row[1])}


def get_withheld_shares(month_id: int) -> int:
    """Return the number of tax-withheld shares for the month (distractor tool)."""
    row = _fetch_one(
        """
        SELECT shares_withheld
        FROM withheld_shares
        WHERE month_id = ?
        """,
        (month_id,),
    )
    return int(row[0])


def get_quarterly_totals(year: int, quarter: int) -> Dict[str, float]:
    """Return a pre-computed quarterly summary as a dict with keys:
        'total_shares' and 'weighted_avg_price' (USD).
    This can provide a shorter reasoning path once the correct quarter is known.
    """
    row = _fetch_one(
        """
        SELECT total_shares, weighted_avg_price
        FROM quarterly_totals
        WHERE year = ? AND quarter = ?
        """,
        (year, quarter),
    )
    return {"total_shares": int(row[0]), "weighted_avg_price": float(row[1])}
