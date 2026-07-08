import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # Default location created by the generator

# ---------------------------------------------------------------------------
# Helper – internal connection context manager
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the synthetic finance database and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return [tuple(r) for r in rows]

# ---------------------------------------------------------------------------
# Public tools to be used by the agent
# ---------------------------------------------------------------------------

def get_membership_stats(plan_category: str) -> List[Tuple[str, int]]:
    """Return a list of (membership_type, members) for the given plan category.

    Example:
        >>> get_membership_stats("smart")
        [("fully_insured", 327900), ("total_commercial_medical", 564700)]
    """
    rows = _query_db(
        """
        SELECT membership_type, members
        FROM membership_stats
        WHERE plan_category = ?
        ORDER BY membership_type
        """,
        (plan_category.lower(),),
    )
    return rows

def get_fully_insured_membership(plan_category: str) -> int:
    """Return the number of fully-insured members for the given plan category."""
    rows = _query_db(
        """SELECT members FROM membership_stats
            WHERE plan_category = ? AND membership_type = 'fully_insured'""",
        (plan_category.lower(),),
    )
    if not rows:
        raise ValueError(f"No fully-insured data for category '{plan_category}'.")
    return rows[0][0]

def get_total_membership(plan_category: str) -> int:
    """Return the *total commercial medical* membership for the given plan category."""
    rows = _query_db(
        """SELECT members FROM membership_stats
            WHERE plan_category = ? AND membership_type = 'total_commercial_medical'""",
        (plan_category.lower(),),
    )
    if not rows:
        raise ValueError(f"No total membership data for category '{plan_category}'.")
    return rows[0][0]

def calculate_percentage(part: int, whole: int, decimals: int = 2) -> float:
    """Return `part / whole * 100` rounded to the specified number of decimals."""
    if whole == 0:
        raise ValueError("'whole' must be non-zero when computing a percentage.")
    percentage = (part / whole) * 100
    return round(percentage, decimals)
