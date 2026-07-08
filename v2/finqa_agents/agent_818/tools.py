import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # All helpers will open a fresh read-only connection when invoked.

# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def list_years_with_shift(bp_shift: int = 100) -> List[int]:
    """
    Return a list of financial statement years (e.g., 2010, 2011, …) for which
    sensitivity data exist for a given parallel interest-rate shift expressed
    in basis points.
    The typical use is to discover which years have a 100-bp scenario stored.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year
        FROM interest_rate_sensitivity
        WHERE bp_shift = ?
        ORDER BY year ASC;
        """,
        (bp_shift,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_cost_increase_millions(year: int, bp_shift: int = 100) -> float:
    """
    For the supplied fiscal year return the projected increase in annual
    interest cost (in millions of USD) corresponding to a given basis-point
    parallel shift.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cost_increase_mil
        FROM interest_rate_sensitivity
        WHERE year = ? AND bp_shift = ?;
        """,
        (year, bp_shift),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No sensitivity data for year={year}, shift={bp_shift}bp")
    return float(row[0])


# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def calculate_average(values: List[float]) -> float:
    """
    Compute the arithmetic mean of a list of numeric values.  Returns 0.0 for an
    empty list.  This generic mathematical helper encourages multi-hop usage: a
    caller must first fetch individual figures (via other tools) and then feed
    them here to derive the final answer.
    """
    if not values:
        return 0.0
    return sum(values) / len(values)
