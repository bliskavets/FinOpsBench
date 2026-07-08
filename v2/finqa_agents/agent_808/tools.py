import sqlite3
from typing import List, Optional, Dict

"""
A curated set of high-level helpers ("tools") that surface just enough
information from the synthetic_finance.db database for an agent to answer the
Starter-brand percentage gain question.  Direct SQL access by an agent is NOT
allowed – every query must go through one of the tool functions defined here.

The design purposefully splits the required information across multiple tools
so that the agent must combine the intermediate results:

1. get_sale_proceeds_usd_mn()   -> provides sale proceeds (in millions USD)
2. get_divestiture_gain_usd_mn() -> provides gain recognised (in millions USD)
3. list_all_divestitures()      -> an auxiliary tool which is *not* required
                                   but might tempt a model to explore.

All numeric amounts are returned as Python floats.  No rounding is performed.
"""

DB_PATH = "synthetic_finance.db"  # location of the SQLite database created by synthetic_db_generator.py

def _query_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to execute a SQL query that is expected to return a single row/column."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return row[0]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Primary tools the agent is *expected* to use
# ---------------------------------------------------------------------------

def get_sale_proceeds_usd_mn(brand_name: str) -> float:
    """Return the sale proceeds (in millions USD) for the specified brand divestiture.
    Example: get_sale_proceeds_usd_mn("Starter") -> 60.0
    Raises ValueError if the brand is not found.
    """
    proceeds = _query_single_value(
        "SELECT proceeds_mn FROM divestitures WHERE lower(brand) = lower(?)", (brand_name,)
    )
    if proceeds is None:
        raise ValueError(f"Brand '{brand_name}' not found in divestitures table.")
    return float(proceeds)


def get_divestiture_gain_usd_mn(brand_name: str) -> float:
    """Return the recognised accounting gain (in millions USD) for the brand divestiture.
    Example: get_divestiture_gain_usd_mn("Starter") -> 28.6
    Raises ValueError if the brand is not found.
    """
    gain = _query_single_value(
        "SELECT gain_mn FROM divestitures WHERE lower(brand) = lower(?)", (brand_name,)
    )
    if gain is None:
        raise ValueError(f"Brand '{brand_name}' not found in divestitures table.")
    return float(gain)

# ---------------------------------------------------------------------------
# Supplementary / distractor tool
# ---------------------------------------------------------------------------

def list_all_divestitures() -> List[str]:
    """Return a list of all brand names that have been divested.

    This tool is *not strictly necessary* for answering the question, but is
    provided to make the environment slightly richer and to potentially divert
    a less-focused agent.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute("SELECT brand FROM divestitures ORDER BY brand ASC")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()

__all__ = [
    "get_sale_proceeds_usd_mn",
    "get_divestiture_gain_usd_mn",
    "list_all_divestitures",
]