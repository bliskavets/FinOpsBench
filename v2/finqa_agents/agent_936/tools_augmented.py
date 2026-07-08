import sqlite3
from typing import List, Tuple, Optional

# Path to the augmented SQLite DB that synthetic_db_generator_augmented.py creates
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
#                           INTERNAL DB HELPER
# ---------------------------------------------------------------------------

def _query_db(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Light-weight helper that executes a read-only query and returns rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
#                              PUBLIC TOOLS
# ---------------------------------------------------------------------------

# ---- TOOLS FOR METADATA ----------------------------------------------------

def list_all_segments() -> List[str]:
    """Return the list of every revenue segment that exists in the database."""
    rows = _query_db("SELECT name FROM segments ORDER BY name")
    return [r[0] for r in rows]


def get_segments_under_business_group(group_name: str) -> List[str]:
    """Return the segments that roll-up to a higher-level business group.

    Currently supported groups (case-insensitive):
      • "Total Treasury & Securities Services"

    For any unsupported name, an empty list is returned so the calling agent
    can decide what to do.
    """
    group_name_lc = group_name.strip().lower()
    if group_name_lc in ["total treasury & securities services", "tss"]:
        return [
            "Treasury Services",
            "Investor Services",
            "Institutional Trust Services",
            "Other",
        ]
    return []

# ---- TOOLS FOR REVENUE -----------------------------------------------------

def get_reported_revenue(year: int, segment_name: str) -> Optional[int]:
    """Fetch the *reported* revenue for one segment and year.

    Returns `None` if the pair does not exist.
    """
    sql = (
        "SELECT r.reported_amount_millions "
        "FROM revenue r JOIN segments s ON r.segment_id = s.id "
        "WHERE r.year = ? AND s.name = ?"
    )
    rows = _query_db(sql, (year, segment_name))
    return rows[0][0] if rows else None


def get_bulk_reported_revenue(year: int, segment_list: List[str]) -> List[Tuple[str, int]]:
    """Convenience wrapper that returns (segment, reported_amount) for every
    segment in the provided list.  Non-existent pairs are silently ignored.
    """
    output = []
    for seg in segment_list:
        amt = get_reported_revenue(year, seg)
        if amt is not None:
            output.append((seg, amt))
    return output

# ---- TOOLS FOR ADJUSTMENTS -------------------------------------------------

def get_adjustments(year: int, adjustment_type: Optional[str] = None) -> List[Tuple[Optional[str], str, int]]:
    """Retrieve adjustments for a given year.

    If `adjustment_type` is provided, it is used as a filter (case-insensitive).

    The returned tuples are: (segment_name_or_None, description, amount).
    """
    if adjustment_type is None:
        sql = (
            "SELECT s.name, a.description, a.amount_millions "
            "FROM adjustments a LEFT JOIN segments s ON a.segment_id = s.id "
            "WHERE a.year = ?"
        )
        params = (year,)
    else:
        sql = (
            "SELECT s.name, a.description, a.amount_millions "
            "FROM adjustments a LEFT JOIN segments s ON a.segment_id = s.id "
            "WHERE a.year = ? AND LOWER(a.type) = ?"
        )
        params = (year, adjustment_type.lower())

    return _query_db(sql, params)

# ---- GENERIC MATH TOOLS ----------------------------------------------------

def sum_amounts(amounts: List[int]) -> int:
    """Return the arithmetic sum of all numbers in the list."""
    return sum(amounts)


def subtract(minuend: int, subtrahend: int) -> int:
    """Return `minuend – subtrahend`.  A tiny helper to force an extra hop."""
    return minuend - subtrahend

# ---- DISTRACTOR / AUXILIARY TOOLS -----------------------------------------

def get_currency_effects(year: int) -> List[int]:
    """Return the list of currency translation gains/losses for the given year.
    The presence of this tool is a distractor for the current task (no currency
    effects should be removed when computing underlying revenue)."""
    rows = _query_db(
        "SELECT amount_millions FROM adjustments WHERE year = ? AND type = 'currency_effect'",
        (year,),
    )
    return [r[0] for r in rows]
