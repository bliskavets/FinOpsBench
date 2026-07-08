import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # All tools internally open this database

# ---------------------------------------------------------------------------
# Helper (internal – NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _connect():
    """Return a connection to the synthetic finance database."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Tools that will be exposed to the agent
# ---------------------------------------------------------------------------

def list_reorg_item_names(year: int) -> List[str]:
    """Return a list with the names of the reorganization-item components that exist for the requested year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT item_name
        FROM   reorg_items
        WHERE  year = ?
          AND  item_name <> 'total reorganization items net'
        ORDER BY item_name
        """,
        (year,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_item_amount(item_name: str, year: int) -> Optional[float]:
    """Return the amount (in millions of USD) for the given item and year. Returns None if not found."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM   reorg_items
        WHERE  year = ? AND item_name = ?
        """,
        (year, item_name),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_total_reorg_amount(year: int) -> Optional[float]:
    """Return the total amount of reorganization items (in millions) for the requested year."""
    return get_item_amount("total reorganization items net", year)


def compute_percentage(part: float, whole: float, digits: int = 1) -> str:
    """Return a percentage string (e.g. "65.3%") rounded to the specified number of digits."""
    if whole == 0:
        raise ValueError("'whole' must be non-zero to compute a percentage")
    pct = round(part / whole * 100, digits)
    fmt = f"{pct:.{digits}f}%" if digits > 0 else f"{int(pct)}%"
    return fmt

# ---------------------------------------------------------------------------
# A couple of decoy tools that are irrelevant for answering the question.
# ---------------------------------------------------------------------------

def get_average_item_amount(year: int) -> float:
    """Return the average (mean) amount of reorg items for the given year (excluding the total row)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(amount_millions)
        FROM   reorg_items
        WHERE  year = ? AND item_name <> 'total reorganization items net'
        """,
        (year,),
    )
    avg_val = cur.fetchone()[0]
    conn.close()
    return avg_val
