import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
A richer toolset built on top of the *augmented* synthetic_finance.db schema.
Tools deliberately expose only high-level, business-friendly operations – never
raw SQL or unrestricted table access – so that an LLM agent must compose
several calls to recover the information necessary to answer the question.

IMPORTANT:  Only **available-for-sale (AFS)** security categories are relevant
for the current task.  Distractor helpers dealing with non-AFS data are also
provided so that the agent can potentially go down the wrong path.
"""

DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Open a *read-only* SQLite connection whenever possible."""
    try:
        return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
#  CORE TOOLS (useful to solve the task)
# ---------------------------------------------------------------------------

def list_available_for_sale_security_categories() -> List[str]:
    """Return the names of every *available-for-sale* security category."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT name
              FROM SecurityCategories
             WHERE available_for_sale = 1
             ORDER BY name
            """
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_lot_codes_for_category(category_name: str) -> List[str]:
    """Return all lot codes that belong to the given security *category* name."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SH.lot_code
              FROM SecurityHoldings AS SH
              JOIN SecurityCategories AS SC ON SH.category_id = SC.id
             WHERE SC.name = ?
            ORDER BY SH.id
            """,
            (category_name,),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError(f"Unknown or empty category: {category_name}")
    return [row[0] for row in rows]


def get_lot_acquisition_cost(lot_code: str) -> float:
    """Return the historical acquisition *cost* (in millions) for a given lot."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT acquisition_cost FROM SecurityHoldings WHERE lot_code = ?",
            (lot_code,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown lot code: {lot_code}")
    return float(row[0])


def get_lot_latest_fair_value(lot_code: str) -> float:
    """Return the most recent *fair value* (in millions) for the specified lot."""
    with _get_connection() as conn:
        cur = conn.cursor()
        # Retrieve holding_id first
        cur.execute(
            "SELECT id FROM SecurityHoldings WHERE lot_code = ?",
            (lot_code,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown lot code: {lot_code}")
        holding_id = row[0]

        # Fetch the latest valuation by date
        cur.execute(
            """
            SELECT fair_value
              FROM SecurityValuations
             WHERE holding_id = ?
          ORDER BY valuation_date DESC
             LIMIT 1
            """,
            (holding_id,),
        )
        val_row = cur.fetchone()
        if val_row is None:
            raise RuntimeError(f"No valuation data for lot {lot_code}")
    return float(val_row[0])

# ---------------------------------------------------------------------------
#  SUPPLEMENTARY / DISTRACTOR TOOLS (not required but may entice exploration)
# ---------------------------------------------------------------------------

def list_all_security_categories() -> List[str]:
    """Return *every* security category regardless of accounting classification."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM SecurityCategories ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def is_category_available_for_sale(category_name: str) -> bool:
    """Indicate whether a category is classified as available-for-sale (AFS)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT available_for_sale FROM SecurityCategories WHERE name = ?",
            (category_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown category: {category_name}")
    return bool(row[0])


def get_average_fair_value_for_category(category_name: str) -> Optional[float]:
    """
    Return the *average* of the *latest* fair values across all lots in a given
    category.  This information is **not** required for the final answer but
    could be useful for alternative reasoning paths.
    """
    lot_codes = get_lot_codes_for_category(category_name)
    if not lot_codes:
        return None
    values = [get_lot_latest_fair_value(code) for code in lot_codes]
    return sum(values) / len(values)
