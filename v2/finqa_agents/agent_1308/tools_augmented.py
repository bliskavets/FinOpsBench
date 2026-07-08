import sqlite3
from typing import List, Optional

"""
Augmented Tools Library
----------------------
This module exposes a richer set of helper functions than the minimalist
`tools.py` bundle.  The utilities are intentionally split into multiple
smaller units to encourage multi-hop reasoning inside agentic pipelines and
(to a lesser extent) to create a few distracting – yet perfectly valid –
code paths.

All functions interact **indirectly** with the underlying SQLite database
(`synthetic_finance.db`).  Direct SQL access is encapsulated in the private
helper `_query_db` so an autonomous agent must rely on these abstractions.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT part of the public toolset) --------------------------
# ---------------------------------------------------------------------------

def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Safely execute *read-only* SQL and return all fetched rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Dimension discovery tools --------------------------------------------------
# ---------------------------------------------------------------------------

def list_all_items() -> List[str]:
    """
    Return every financial line-item stored in the warehouse, ordered
    alphabetically.  Useful for discovery when the agent does not remember
    the exact wording of a particular metric.
    """
    rows = _query_db("SELECT name FROM items ORDER BY name ASC")
    return [r[0] for r in rows]


def search_items_by_keyword(keyword: str) -> List[str]:
    """
    Perform a *case-insensitive* substring search over item names and return
    matching entries.  Example:
        search_items_by_keyword("capital") → ["working capital", "total capital"]
    """
    pattern = f"%{keyword.lower()}%"
    rows = _query_db(
        "SELECT name FROM items WHERE lower(name) LIKE ? ORDER BY name", (pattern,)
    )
    return [r[0] for r in rows]


def list_years_for_item(item_name: str, segment: str = "consolidated") -> List[int]:
    """
    List fiscal years for which *segment-specific* balance-sheet data exists
    for the requested item.  The default segment is "consolidated" which is
    generally what headline metrics correspond to.
    """
    rows = _query_db(
        """
        SELECT DISTINCT year
        FROM balance_sheet_amounts b
        JOIN items i USING (item_id)
        WHERE i.name = ? AND b.segment = ?
        ORDER BY year
        """,
        (item_name, segment),
    )
    return [r[0] for r in rows]


def list_segments_for_item_year(item_name: str, year: int) -> List[str]:
    """Return all segments that report the specified item in the given year."""
    rows = _query_db(
        """
        SELECT DISTINCT segment
        FROM balance_sheet_amounts b
        JOIN items i USING (item_id)
        WHERE i.name = ? AND b.year = ?
        ORDER BY segment
        """,
        (item_name, year),
    )
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Data-retrieval tools -------------------------------------------------------
# ---------------------------------------------------------------------------

def get_balance_sheet_amount(
    year: int, item_name: str, segment: str = "consolidated"
) -> Optional[float]:
    """
    Fetch the *amount* (in millions) recorded for a given line-item within a
    specified fiscal year and corporate segment.  Returns `None` if the data
    is missing, rather than raising — this lets an agent probe availability
    without immediately erroring out.
    """
    rows = _query_db(
        """
        SELECT amount
        FROM balance_sheet_amounts b
        JOIN items i USING (item_id)
        WHERE b.year = ? AND i.name = ? AND b.segment = ?
        """,
        (year, item_name, segment),
    )
    return rows[0][0] if rows else None


def get_income_statement_amount(year: int, item_name: str) -> Optional[float]:
    """Noise helper: retrieve income-statement data (often not relevant)."""
    rows = _query_db(
        """
        SELECT amount
        FROM income_statement_amounts s
        JOIN items i USING (item_id)
        WHERE s.year = ? AND i.name = ?
        """,
        (year, item_name),
    )
    return rows[0][0] if rows else None


def get_cash_flow_amount(year: int, item_name: str) -> Optional[float]:
    """Noise helper: retrieve cash-flow statement data (often not relevant)."""
    rows = _query_db(
        """
        SELECT amount
        FROM cash_flow_statement_amounts c
        JOIN items i USING (item_id)
        WHERE c.year = ? AND i.name = ?
        """,
        (year, item_name),
    )
    return rows[0][0] if rows else None

# ---------------------------------------------------------------------------
# Calculation utilities -----------------------------------------------------
# ---------------------------------------------------------------------------

def calculate_raw_change(new_value: float, old_value: float) -> float:
    """Return the arithmetic difference *new − old* (still in millions)."""
    return new_value - old_value


def format_percentage_change(new_value: float, old_value: float) -> str:
    """
    Compute the *percentage* difference from `old_value` to `new_value` and
    format it with one decimal place followed by a percent sign so it can be
    echoed directly in natural-language answers.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from 0.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{pct:.1f}%"

# ---------------------------------------------------------------------------
# Convenience wrappers (slightly higher-level) ------------------------------
# ---------------------------------------------------------------------------

def get_consolidated_working_capital(year: int) -> Optional[float]:
    """
    Direct helper for the canonical metric referenced in the ask:
    return *working capital* from the **consolidated** balance-sheet segment.
    """
    return get_balance_sheet_amount(year, "working capital", segment="consolidated")

# ---------------------------------------------------------------------------
# Friendly __all__ for automatic tool discovery -----------------------------
# ---------------------------------------------------------------------------

__all__ = [
    # discovery
    "list_all_items",
    "search_items_by_keyword",
    "list_years_for_item",
    "list_segments_for_item_year",
    # retrieval
    "get_balance_sheet_amount",
    "get_consolidated_working_capital",
    "get_income_statement_amount",
    "get_cash_flow_amount",
    # calculations
    "calculate_raw_change",
    "format_percentage_change",
]
