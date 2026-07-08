import sqlite3
from typing import List, Optional, Tuple

"""
tools_augmented.py
~~~~~~~~~~~~~~~~~~
A richer set of abstractions on top of the *augmented* SQLite database
`synthentic_finance.db`.  Some tools are directly useful to solve the target
question (growth in consolidated net sales between 2007 and 2009), whereas
others expose additional – mostly irrelevant – information that may lead an
incautious agent down longer reasoning paths.

IMPORTANT:  None of the tools allows free-form SQL.  Every query is wrapped in
an explicit Python function so that the agent must decide which building
blocks to chain together.
"""

DB_PATH = "synthetic_finance.db"  # read-only connections are opened ad-hoc

# ---------------------------------------------------------------------------
#  Internal helpers
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Optional[float]:
    """Execute a SQL query expected to return exactly one row × one column."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()

# ---------------------------------------------------------------------------
#  Segment discovery helpers (creates an extra hop before numeric retrieval)
# ---------------------------------------------------------------------------

def list_all_segment_names() -> List[str]:
    """Return the full list of segment names available in the database."""
    rows = _fetch_all("SELECT name FROM segments ORDER BY segment_id;", ())
    return [r[0] for r in rows]


def get_segment_id_by_name(partial_name: str) -> int:
    """
    Return the *segment_id* whose name contains the given partial_name
    (case-insensitive).  Raises ValueError if no match is found or if the
    pattern is ambiguous.
    """
    rows = _fetch_all(
        "SELECT segment_id, name FROM segments WHERE LOWER(name) LIKE LOWER(?) ;",
        (f"%{partial_name}%",),
    )
    if not rows:
        raise ValueError(f"No segment matches '{partial_name}'")
    if len(rows) > 1:
        raise ValueError(
            f"Ambiguous segment spec '{partial_name}' – matches {[r[1] for r in rows]}"
        )
    return int(rows[0][0])

# ---------------------------------------------------------------------------
#  Core financial retrieval tools (needed for the gold plan)
# ---------------------------------------------------------------------------

def get_segment_net_sales(segment_id: int, year: int) -> float:
    """Net sales (in millions USD) for the specified segment & year."""
    val = _fetch_one(
        "SELECT net_sales_millions FROM segment_financials WHERE segment_id = ? AND year = ?;",
        (segment_id, year),
    )
    if val is None:
        raise ValueError(f"No net sales data for segment {segment_id} in {year}")
    return float(val)


def get_segment_share_fraction(segment_id: int, year: int) -> float:
    """Return the share (0–1) that this segment contributed to consolidated sales."""
    val = _fetch_one(
        "SELECT share_fraction FROM segment_share WHERE segment_id = ? AND year = ?;",
        (segment_id, year),
    )
    if val is None:
        raise ValueError(
            f"No share-of-consolidated data for segment {segment_id} in {year}"
        )
    return float(val)

# ---------------------------------------------------------------------------
#  Utility math tools
# ---------------------------------------------------------------------------

def multiply_numbers(a: float, b: float) -> float:
    """Return the product *a × b* (handy for deriving consolidated figures)."""
    return a * b


def percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("old_value is zero – percentage change undefined")
    return (new_value - old_value) / old_value * 100.0


def add_numbers(a: float, b: float) -> float:
    """Simple addition helper that returns *a + b*.  Mostly for summing quarters."""
    return a + b

# ---------------------------------------------------------------------------
#  Additional (mostly distractor) tools – not required by the gold plan
# ---------------------------------------------------------------------------

def get_consolidated_net_sales(year: int) -> float:
    """Return company-wide consolidated net sales (in millions) for *year*."""
    val = _fetch_one(
        "SELECT net_sales_millions FROM consolidated_financials WHERE year = ?;",
        (year,),
    )
    if val is None:
        raise ValueError(f"No consolidated data for year {year}")
    return float(val)


def get_quarterly_consolidated_net_sales(year: int, quarter: str) -> float:
    """Return consolidated sales for *year* and *quarter* (e.g. 'Q1')."""
    q = quarter.upper()
    if q not in {"Q1", "Q2", "Q3", "Q4"}:
        raise ValueError("quarter must be one of 'Q1' … 'Q4'")
    val = _fetch_one(
        "SELECT net_sales_millions FROM quarterly_consolidated WHERE year = ? AND quarter = ?;",
        (year, q),
    )
    if val is None:
        raise ValueError(f"No quarterly data for {q} {year}")
    return float(val)


__all__ = [
    # discovery
    "list_all_segment_names",
    "get_segment_id_by_name",
    # core retrieval
    "get_segment_net_sales",
    "get_segment_share_fraction",
    # math helpers
    "multiply_numbers",
    "percentage_change",
    "add_numbers",
    # distractors
    "get_consolidated_net_sales",
    "get_quarterly_consolidated_net_sales",
]