import sqlite3
from pathlib import Path
from typing import List

# -----------------------------------------------------------------------------
# Internal helper (not exposed as a tool) – establishes a read-only connection
# -----------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection():
    """Return a context-managed read-only SQLite connection to the synthetic
    finance database. The helper encapsulates the DB location so individual
    tools never need to know the file system layout.
    """
    # `uri=True` is required for the immutable flag to work
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)

# -----------------------------------------------------------------------------
# Exposed tools
# -----------------------------------------------------------------------------

def get_metric_ids_containing(keyword: str) -> List[int]:
    """Return a list of *ids* from the `tax_rates` table whose *metric* field
    contains the given keyword (case-insensitive).  
    This is useful when the exact metric name is unknown and we want to perform
    a fuzzy search first, fetch a subset of candidate metrics, and then use
    other tools to drill down further.

    Example:
        ids = get_metric_ids_containing("gaap")
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT id FROM tax_rates
            WHERE LOWER(metric) LIKE '%' || LOWER(?) || '%';
            """,
            (keyword,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_tax_rate(metric_id: int, year: int) -> float:
    """Given a *metric_id* (obtained, for example, via `get_metric_ids_containing`)
    and a *year*, return the numeric tax rate (as a float, e.g. 40.1 for 40.1%).
    Raises a `ValueError` if the rate is not found.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT rate FROM tax_rates
            WHERE id = ? AND year = ?;
            """,
            (metric_id, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No rate found for metric_id={metric_id} and year={year}.")
    return float(row[0])


def calculate_difference(rate_a: float, rate_b: float, decimal_places: int = 1) -> str:
    """Return the *formatted* percentage‐point difference between *rate_a* and
    *rate_b* (i.e. rate_a − rate_b) with the requested number of decimal places.

    The result **includes** the percent sign, e.g. "9.3%".
    """
    diff = round(rate_a - rate_b, decimal_places)
    format_str = f"{{:.{decimal_places}f}}%"
    return format_str.format(diff)