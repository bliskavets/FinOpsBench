import sqlite3
from typing import List, Sequence

"""
Extended toolset for the *augmented* synthetic finance environment
-----------------------------------------------------------------
These helpers expose **read-only** abstractions on top of the SQLite database
created by ``synthetic_db_generator_augmented.py``.  They purposely provide
only *granular* access so that answering a high-level question requires
multiple tool invocations (e.g. enumerating regions, fetching per-region
figures, summing them, …).
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal utility – open the DB **read-only & immutable** so that agents
# cannot tamper with the data.
# ---------------------------------------------------------------------------

def _get_conn():
    uri = f"file:{DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# TOOL 1 – list all business segments
# ---------------------------------------------------------------------------

def list_segments() -> List[str]:
    """Return all segment identifiers available in the database."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT segment FROM segments ORDER BY segment;")
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# TOOL 2 – list canonical category names that belong to a given segment
# ---------------------------------------------------------------------------

def list_revenue_categories(segment: str) -> List[str]:
    """
    Parameters
    ----------
    segment : str
        Business segment name (case-insensitive).
    Returns
    -------
    list[str]
        Canonical revenue category identifiers that map to *segment*.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT canonical_name
            FROM   categories
            WHERE  lower(segment) = lower(?)
            ORDER  BY canonical_name;
            """,
            (segment,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# TOOL 3 – regions helper
# ---------------------------------------------------------------------------

def list_regions() -> List[str]:
    """Return the geographical regions used to split revenues."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT region FROM net_revenues ORDER BY region;")
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# TOOL 4 – fetch a *single* revenue fact (category × year × region)
# ---------------------------------------------------------------------------

def get_net_revenue(category: str, year: int, region: str) -> float:
    """
    Retrieve the net-revenue amount (in millions) for *category*, *year* and
    *region*.
    Missing combinations return 0.0.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT nr.amount_millions
            FROM   categories AS c
            JOIN   net_revenues AS nr ON nr.category_id = c.id
            WHERE  lower(c.canonical_name) = lower(?)
              AND  nr.year = ?
              AND  nr.region = ?;
            """,
            (category, year, region),
        )
        row = cur.fetchone()
    return float(row[0]) if row else 0.0

# ---------------------------------------------------------------------------
# TOOL 5 – basic arithmetic helpers the agent must call to aggregate results
# ---------------------------------------------------------------------------

def sum_numbers(values: Sequence[float]) -> float:
    """Return the arithmetic sum of *values*."""
    return float(sum(values))


def compute_percentage(part: float, whole: float) -> str:
    """Return *part* as a percentage of *whole*, rounded, suffixed with '%'."""
    if whole == 0:
        return "undefined"
    return f"{round((part / whole) * 100)}%"

# ---------------------------------------------------------------------------
# __all__ – expose tools for automatic discovery by the agent harness
# ---------------------------------------------------------------------------
__all__ = [
    "list_segments",
    "list_revenue_categories",
    "list_regions",
    "get_net_revenue",
    "sum_numbers",
    "compute_percentage",
]