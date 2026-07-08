import sqlite3
from typing import List, Tuple, Dict, Optional

DB_PATH = "synthetic_finance.db"  # All tools will connect to the same SQLite file


def _get_connection():
    """Utility: open a read-only connection to the synthetic database."""
    # The URI trick (`mode=ro`) prevents accidental writing via the tools layer.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#  TOOL 1
# ---------------------------------------------------------------------------

def find_quarter_ids_by_month_and_year(month: str, year: int) -> List[int]:
    """Return a list of row IDs for quarters whose label mentions *month* and *year*.

    Example call:
        find_quarter_ids_by_month_and_year("September", 2005)
    """
    month_lower = month.lower()
    year_str = str(year)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id FROM stock_price_ranges
        WHERE lower(quarter_label) LIKE ? AND quarter_label LIKE ?
        """,
        (f"%{month_lower}%", f"%{year_str}%"),
    )
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
#  TOOL 2
# ---------------------------------------------------------------------------

def get_high_low_by_quarter_id(quarter_id: int) -> Optional[Dict[str, float]]:
    """Given a quarter row ID, return a dictionary with keys 'high' and 'low'.

    Returns None if the ID does not exist.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT high_price, low_price
        FROM stock_price_ranges
        WHERE id = ?
        """,
        (quarter_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return {"high": row[0], "low": row[1]}


# ---------------------------------------------------------------------------
#  TOOL 3 (auxiliary – may distract the agent)
# ---------------------------------------------------------------------------

def get_quarter_label(quarter_id: int) -> Optional[str]:
    """Return the human-readable label for the specified quarter row ID."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT quarter_label FROM stock_price_ranges WHERE id = ?
        """,
        (quarter_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row:
        return row[0]
    return None