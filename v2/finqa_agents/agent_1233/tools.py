import sqlite3
from pathlib import Path
from typing import List, Union

# ---------------------------------------------------------------------------
# Tool layer for the synthetic finance environment (base version)
# ---------------------------------------------------------------------------
# Each tool is a SMALL, FOCUSED helper that executes one well-defined query on
# the underlying SQLite database and returns the result in a Python-native
# type.  The tools intentionally expose only high-level finance semantics – the
# agent never interacts with raw SQL.
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the finance DB."""
    # URI trick to open database in read-only mode (prevents an agent from
    # performing side-effecting SQL if it ever gains access to the connection).
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Primary tools required to solve the question
# ---------------------------------------------------------------------------

def list_years_with_metric(metric: str) -> List[int]:
    """Return a sorted list of years for which the given metric is available.

    Example usage:
        years = list_years_with_metric("intrinsic value")
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT year
            FROM option_metrics
            WHERE metric = ?
            ORDER BY year ASC;
            """,
            (metric.lower(),),  # stored in lower-case in DB
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_metric_value(metric: str, year: int) -> Union[float, None]:
    """Return the numeric value for a given metric/year, or None if absent."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM option_metrics
            WHERE metric = ? AND year = ?;
            """,
            (metric.lower(), year),
        )
        row = cur.fetchone()
    return None if row is None else row[0]
