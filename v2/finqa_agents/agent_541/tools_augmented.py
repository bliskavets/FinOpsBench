import sqlite3
from typing import List, Union, Tuple

"""
Augmented Tools Layer
---------------------
These tools expose *higher–level* operations over the augmented synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

Design philosophy
=================
1. The path to the answer should require **multiple steps**.  Therefore the tools
   have been atomised – retrieving raw data is separated from numeric
   transformations.
2. A few extra/distractor utilities are provided.  They are accurate but **not
   necessary** to solve the target task.  This encourages the agent to reason
   about which information it truly needs.

All monetary amounts are stored in *thousands* of USD (same as the source 10-K
snippet).
"""

DB_PATH: str = "synthetic_finance.db"  # default path used by the generators

# ---------------------------------------------------------------------------
# Internal helpers – not meant to be called by agents directly
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SELECT query and return *all* resulting rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()


def _fetchone_val(query: str, params: Tuple = ()) -> Union[int, float]:
    """Run a SELECT that is expected to yield exactly one row / one column."""
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("No rows returned for query: %s" % query)
    return rows[0][0]

# ---------------------------------------------------------------------------
# Public – Agent-visible tools
# ---------------------------------------------------------------------------

def list_all_segments() -> List[str]:
    """Return a list with the *names* of every operating segment currently in the DB."""
    rows = _fetchall("SELECT name FROM segments WHERE is_active = 1 ORDER BY name;")
    return [r[0] for r in rows]


def get_segment_id(segment_name: str) -> int:
    """Translate a human-readable segment name into its numeric primary key."""
    val = _fetchone_val(
        "SELECT segment_id FROM segments WHERE lower(name) = lower(?);", (segment_name,)
    )
    return int(val)


def get_yearly_amount(segment_identifier: Union[int, str], year: int) -> float:
    """
    Retrieve the yearly *amount* for a given segment and year.

    The segment can be passed as either its *name* (str) or *id* (int).  Thousands USD.
    """
    if isinstance(segment_identifier, str):
        segment_id = get_segment_id(segment_identifier)
    else:
        segment_id = int(segment_identifier)

    amt = _fetchone_val(
        """
        SELECT amount FROM yearly_financials
        WHERE segment_id = ? AND year = ?;
        """,
        (segment_id, year),
    )
    return float(amt)


def get_quarterly_amount(segment_name: str, year: int, quarter: int) -> float:
    """
    Fetch a single quarterly amount (potentially *misleading* for the final task).
    Not needed for computing the requested variation but offered nonetheless.
    """
    amt = _fetchone_val(
        """
        SELECT q.amount FROM quarterly_financials q
        JOIN segments s ON s.segment_id = q.segment_id
        WHERE lower(s.name) = lower(?) AND q.year = ? AND q.quarter = ?;
        """,
        (segment_name, year, quarter),
    )
    return float(amt)


def compute_percentage_change(start_amount: float, end_amount: float) -> float:
    """
    Generic arithmetic helper – returns the percentage change from *start_amount*
    to *end_amount* (negative means a decrease).
    Example: start=100, end=90  ->  -10.0
    """
    if start_amount == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a zero baseline.")
    return (end_amount - start_amount) / start_amount * 100.0


def calculate_variation_between_percentages(pct_a: float, pct_b: float) -> float:
    """Return the absolute difference (in percentage points) between two rates."""
    return abs(pct_a - pct_b)

# ---------------------------------------------------------------------------
# Additional distractor / informational tools – *not* required for the answer
# ---------------------------------------------------------------------------

def get_total_yearly_amount(year: int) -> float:
    """Retrieve the consolidated amount across *all* segments for a given year."""
    total = _fetchone_val(
        "SELECT SUM(amount) FROM yearly_financials WHERE year = ?;", (year,)
    )
    return float(total)


def get_random_industry_benchmark(metric_name: str) -> float:
    """
    Returns a fabricated industry benchmark value for the requested metric.  Purely
    decorative – has no relevance to the core calculation but may tempt a naïve
    agent to compare against it.
    """
    import random
    rng = random.Random(metric_name)  # deterministic per metric
    return round(rng.uniform(-5.0, 5.0), 2)
