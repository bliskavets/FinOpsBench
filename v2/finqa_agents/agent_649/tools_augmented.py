import sqlite3
from typing import List, Optional

"""
Tools (augmented version)
========================
These tools sit on top of the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.  They purposefully expose only narrow,
semantically-meaningful entry points rather than raw SQL access so that an
agent must chain several calls to arrive at the final answer.

Database recap (relevant tables)
--------------------------------
1. commitment_categories  (id, name, long_desc)
2. commitment_buckets     (id, bucket_name, horizon_yrs)
3. commitment_amounts     (id, category_id, bucket_id, amount_mn)

`horizon_yrs` represents the *upper* bound (in years) of each time bucket
except for open-ended buckets which carry an arbitrary large number (e.g.
999 for "after_2019").
"""

DB_PATH = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
# Internal helper – NOT exposed to the agent                               
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Optional[tuple] = None) -> List[tuple]:
    params = params or ()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Optional[tuple] = None):
    rows = _fetchall(query, params)
    if not rows:
        return None
    return rows[0]

# ===========================================================================
# PUBLIC TOOLS (what the agent can call)
# ===========================================================================

# --- Discovery helpers ------------------------------------------------------

def list_available_buckets() -> List[str]:
    """Return every time-bucket label that exists in the database."""
    rows = _fetchall("SELECT bucket_name FROM commitment_buckets ORDER BY bucket_name;")
    return [r[0] for r in rows]


def get_buckets_longer_than(years: int) -> List[str]:
    """Return bucket names whose horizon is **strictly greater** than the given years."""
    rows = _fetchall(
        "SELECT bucket_name FROM commitment_buckets WHERE horizon_yrs IS NOT NULL AND horizon_yrs > ?;",
        (years,),
    )
    return [r[0] for r in rows]


def list_commitment_categories() -> List[str]:
    """Return every commitment category contained in the disclosure table."""
    rows = _fetchall("SELECT name FROM commitment_categories ORDER BY name;")
    return [r[0] for r in rows]

# --- Amount retrieval -------------------------------------------------------

def get_amount_for_category_and_bucket(category: str, bucket: str) -> float:
    """Return the numeric amount (in millions) for the given category/time-bucket."""
    row = _fetchone(
        """
        SELECT ca.amount_mn
        FROM commitment_amounts ca
        JOIN commitment_categories c  ON ca.category_id = c.id
        JOIN commitment_buckets   b  ON ca.bucket_id   = b.id
        WHERE LOWER(c.name) = LOWER(?) AND LOWER(b.bucket_name) = LOWER(?);
        """,
        (category, bucket),
    )
    return float(row[0]) if row else 0.0


def get_total_amount_for_category(category: str) -> float:
    """Return the *total* amount (millions) for the specified category (bucket = "total")."""
    return get_amount_for_category_and_bucket(category, "total")

# --- Convenience maths/formatting ------------------------------------------

def calculate_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Return `part / whole * 100`, rounded to *decimals* decimal places."""
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentages.")
    return round((part / whole) * 100, decimals)


def format_percentage(pct: float) -> str:
    """Format according to financial-statement convention (omit leading zero <1%)."""
    if pct < 1.0:
        return f".{str(pct).split('.')[-1]}%"
    return f"{pct}%"

# --- Distractor utilities (not needed for correct plan but tempt agents) ----

def get_operating_leases_total() -> float:
    """Total operating-lease commitments (irrelevant to the target question)."""
    return get_total_amount_for_category("operating leases")


def get_purchase_obligations_long_dated() -> float:
    """Return purchase obligations that mature after five years (distractor)."""
    long_buckets = get_buckets_longer_than(5)
    total = 0.0
    for b in long_buckets:
        total += get_amount_for_category_and_bucket("purchase obligations", b)
    return total
