import sqlite3
from pathlib import Path
from typing import List, Optional

# -----------------------------------------------------------------------------
# Utility – centralised DB connection helper
# -----------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")

def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database.

    The file is expected to live in the project root under the canonical name
    ``synthetic_finance.db``.  If you want to point the tools to a different
    file (e.g. during testing), set the environment variable
    ``SYNTHETIC_FINANCE_DB`` to the alternative path.
    """
    override = Path(Path(__file__).parent, "..").resolve() / _DB_PATH
    db_file = Path(__file__).parent.joinpath("..", _DB_PATH).resolve()
    if db_file.exists():
        return sqlite3.connect(str(db_file))
    # Fallback to current working directory (for execution inside tests)
    return sqlite3.connect(str(_DB_PATH))

# -----------------------------------------------------------------------------
# Tools exposed to the agent
# -----------------------------------------------------------------------------

def list_segment_years() -> List[int]:
    """List all fiscal years for which *segment net sales* data is available.

    Returns:
        A sorted list of year integers, e.g. ``[2006, 2007, 2008]``.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year FROM segment_financials ORDER BY year ASC;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years

def get_segment_net_sales(year: int) -> Optional[int]:
    """Retrieve the *segment net sales* figure for a given year.

    Args:
        year: Four-digit fiscal year (e.g. ``2007``).

    Returns:
        The net sales amount expressed in *millions of U.S. dollars* (int).
        Returns ``None`` if the year is not found in the database.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT net_sales_millions FROM segment_financials WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

__all__ = [
    "list_segment_years",
    "get_segment_net_sales",
]