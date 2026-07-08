import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper for opening a read-only connection (so that accidental writes are
# avoided when tools are used by an agent).
# ---------------------------------------------------------------------------

def _get_conn():
    """Return a read-only sqlite connection to the synthetic finance DB."""
    # Opening in URI mode with immutable=1 prevents write attempts.
    uri = f"file:{DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def list_available_revenue_categories() -> List[str]:
    """
    Return a list with all revenue categories stored in the database.

    Example usage:
        >>> list_available_revenue_categories()
        ['icbc', 'equity_securities_excl_icbc', ...]
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT category FROM net_revenues ORDER BY category;")
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_net_revenues_for_category_and_year(category: str, year: int) -> float:
    """
    Retrieve net revenues (in millions) for the specified *category* and *year*.

    Parameters
    ----------
    category : str
        The revenue category name as stored in the database. Case-insensitive.
    year : int
        The fiscal year of interest (e.g., 2011).

    Returns
    -------
    float
        Net revenues expressed in millions. If the pair is not found, 0.0 is
        returned.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM   net_revenues
            WHERE  lower(category) = lower(?) AND year = ?;
            """,
            (category, year),
        )
        row = cur.fetchone()
    return float(row[0]) if row else 0.0

# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def compute_percentage(part: float, whole: float) -> str:
    """
    Compute *part* as a percentage of *whole* and return a rounded string with
    the percent symbol.

    This helper allows an agent to offload simple arithmetic, making tool usage
    a required hop in the reasoning chain.
    """
    if whole == 0:
        return "undefined"
    return f"{round((part / whole) * 100)}%"

# ---------------------------------------------------------------------------
# Expose tools to the agent framework
# ---------------------------------------------------------------------------
__all__ = [
    "list_available_revenue_categories",
    "get_net_revenues_for_category_and_year",
    "compute_percentage",
]