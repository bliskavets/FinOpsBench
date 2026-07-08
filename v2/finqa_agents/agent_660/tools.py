import sqlite3
from pathlib import Path
from typing import List, Optional

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection(db_path: Optional[Path] = None):
    """Return a *fresh* SQLite connection to the synthetic finance DB.

    If *db_path* is *None*, the function assumes that the database lives in the
    same directory as this *tools.py* file under the name *synthetic_finance.db*.
    """
    if db_path is None:
        db_path = _DB_PATH
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_share_repurchase_amount_millions(year: int) -> float:
    """Return the number of common shares repurchased (in millions) for *year*.

    Example usage (pseudo-code for an agent):
        amount_2016 = get_share_repurchase_amount_millions(2016)
    """
    query = """
        SELECT amount_millions
        FROM   share_repurchases
        WHERE  year = ?
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No share-repurchase data available for {year}.")
        return float(row[0])


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_all_years_with_repurchase_data() -> List[int]:
    """Return a list of years for which share-repurchase data exist in the DB.

    This is useful when an agent does not know a-priori which years are
    available and wants to explore first before requesting specific data.
    """
    query = "SELECT year FROM share_repurchases ORDER BY year DESC;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query)
        return [int(r[0]) for r in cur.fetchall()]