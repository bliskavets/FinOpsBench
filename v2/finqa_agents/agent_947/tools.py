import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper to obtain a read-only connection
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a connection to the synthetic finance database (read-only)."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found. Make sure synthetic_db_generator.py has been executed first."
        )
    # `uri=True` allows us to open the DB in read-only mode (safety)
    return sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Tool 1: Resolve segment name → segment_id
# ---------------------------------------------------------------------------

def get_segment_id_by_name(segment_name: str) -> int:
    """
    Retrieve the numeric identifier (segment_id) for a given business segment.

    Arguments
    ---------
    segment_name : str
        Human-readable name of the segment (case-insensitive match).

    Returns
    -------
    int
        Internal segment identifier.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT id FROM segments WHERE lower(name)=lower(?)", (segment_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Segment '{segment_name}' not found in database.")
        return row[0]

# ---------------------------------------------------------------------------
# Tool 2: Fetch net sales (in millions) for a segment and year
# ---------------------------------------------------------------------------

def get_segment_net_sales_millions(segment_id: int, year: int) -> float:
    """
    Obtain the net sales (in millions of dollars) recorded by a given segment
    in a particular fiscal year.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT net_sales_millions
            FROM segment_net_sales
            WHERE segment_id=? AND year=?
            """,
            (segment_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Net sales for segment_id={segment_id} in {year} not found."
            )
        return float(row[0])

# ---------------------------------------------------------------------------
# Tool 3: Fetch share percentage of consolidated sales for a segment & year
# ---------------------------------------------------------------------------

def get_segment_share_percent(segment_id: int, year: int) -> float:
    """
    Retrieve what percentage of the company’s consolidated net sales was
    contributed by the specified segment during the given year.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT share_percent
            FROM segment_consolidated_share
            WHERE segment_id=? AND year=?
            """,
            (segment_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Share percentage for segment_id={segment_id} in {year} not found."
            )
        return float(row[0])

# ---------------------------------------------------------------------------
# Tool 4: Helper computation – consolidated sales from segment figures
# ---------------------------------------------------------------------------

def compute_consolidated_sales_millions(segment_sales_millions: float, share_percent: float) -> float:
    """
    Calculate total consolidated net sales (in millions) when we know:
      • the segment’s own net sales in that year, and
      • the percentage that those sales represent of the whole company.

    consolidated = segment_sales / (share_percent / 100)
    """
    if share_percent == 0:
        raise ValueError("Share percentage cannot be zero.")
    return segment_sales_millions / (share_percent / 100.0)
