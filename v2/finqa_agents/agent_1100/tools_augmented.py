import sqlite3
from datetime import datetime
from typing import List, Tuple, Dict

"""
A richer set of abstractions built on top of the *augmented* synthetic finance
SQLite database.  These helpers purposely expose the information in several
small, composable pieces so that an agent must chain multiple calls (multi-hop
reasoning) to reach the final answer.

The ground-truth data live inside the following logical identifiers:
    company:  ticker "XYZ"  (company_id = 1)
    class  :  "Class A" (class_id = 1)

Nothing in this file assumes the agent knows those identifiers a-priori – it
can discover them via the furnished tools.
"""

DB_PATH = "synthetic_finance.db"  # default path used by the generators

# -----------------------------------------------------------------------------
# Low-level DB helper (internal) – read-only queries
# -----------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -----------------------------------------------------------------------------
# Company discovery helpers
# -----------------------------------------------------------------------------

def list_companies() -> List[Dict]:
    """Return a list with **all** companies present in the database.

    Each element is a dict::
        {"company_id": 1, "ticker": "XYZ", "name": "Example Corp"}
    """
    rows = _fetchall("SELECT company_id, ticker, name FROM companies ORDER BY company_id")
    return [{"company_id": cid, "ticker": t, "name": n} for cid, t, n in rows]


def get_company_id_by_ticker(ticker: str) -> int:
    """Look up *company_id* using its ticker symbol (case-insensitive)."""
    rows = _fetchall(
        "SELECT company_id FROM companies WHERE LOWER(ticker) = LOWER(?)", (ticker,)
    )
    if not rows:
        raise ValueError(f"Company with ticker '{ticker}' not found.")
    return int(rows[0][0])

# -----------------------------------------------------------------------------
# Share class helpers
# -----------------------------------------------------------------------------

def get_share_classes(company_id: int) -> List[Dict]:
    """List every share class that belongs to *company_id*.

    Returns::
        [{"class_id": 1, "class_name": "Class A"}, ...]
    """
    rows = _fetchall(
        "SELECT class_id, class_name FROM share_classes WHERE company_id = ? ORDER BY class_id",
        (company_id,),
    )
    return [
        {"class_id": cid, "class_name": cname}
        for cid, cname in rows
    ]

# -----------------------------------------------------------------------------
# Quarterly price exploration helpers
# -----------------------------------------------------------------------------

def list_quarters_for_year(company_id: int, class_id: int, year: int) -> List[str]:
    """Return all *quarter_label*s that exist for the specified (company, class, year)."""
    rows = _fetchall(
        """
        SELECT quarter_label
        FROM quarterly_prices
        WHERE company_id = ? AND class_id = ? AND year = ?
        ORDER BY quarter_label
        """,
        (company_id, class_id, year),
    )
    return [r[0] for r in rows]


def get_quarterly_high_price(company_id: int, class_id: int, year: int, quarter_label: str) -> float:
    """Fetch the *high_price* for a single quarterly record."""
    rows = _fetchall(
        """
        SELECT high_price
        FROM quarterly_prices
        WHERE company_id = ? AND class_id = ? AND year = ? AND quarter_label = ?
        """,
        (company_id, class_id, year, quarter_label),
    )
    if not rows:
        raise ValueError("No matching quarterly high price found.")
    return float(rows[0][0])

# -----------------------------------------------------------------------------
# Simple maths utility – deliberately separated to force one extra hop
# -----------------------------------------------------------------------------

def calculate_growth_rate(initial_price: float, final_price: float) -> float:
    """Compute percentage growth (final vs. initial)."""
    if initial_price == 0:
        raise ValueError("initial_price cannot be zero")
    return (final_price - initial_price) / initial_price * 100.0

# -----------------------------------------------------------------------------
# Additional *decoy* / informational helpers (not strictly needed)
# -----------------------------------------------------------------------------

def get_quarterly_low_price(company_id: int, class_id: int, year: int, quarter_label: str) -> float:
    """Return the *low_price* – may lure the agent down a wrong path."""
    rows = _fetchall(
        """
        SELECT low_price
        FROM quarterly_prices
        WHERE company_id = ? AND class_id = ? AND year = ? AND quarter_label = ?
        """,
        (company_id, class_id, year, quarter_label),
    )
    if not rows:
        raise ValueError("No matching quarterly low price found.")
    return float(rows[0][0])


def get_latest_close_price(company_id: int, class_id: int) -> float:
    """Return the most recent *close_price* from the daily_prices table (noise)."""
    rows = _fetchall(
        """
        SELECT close_price
        FROM daily_prices
        WHERE company_id = ? AND class_id = ?
        ORDER BY trade_date DESC
        LIMIT 1
        """,
        (company_id, class_id),
    )
    if not rows:
        raise ValueError("No daily prices for given identifiers.")
    return float(rows[0][0])

# -----------------------------------------------------------------------------
# Re-export public symbols so that `from tools_augmented import *` is clean.
# -----------------------------------------------------------------------------

__all__ = [
    # company helpers
    "list_companies",
    "get_company_id_by_ticker",
    # share class helpers
    "get_share_classes",
    # quarterly helpers
    "list_quarters_for_year",
    "get_quarterly_high_price",
    # maths
    "calculate_growth_rate",
    # decoys
    "get_quarterly_low_price",
    "get_latest_close_price",
]