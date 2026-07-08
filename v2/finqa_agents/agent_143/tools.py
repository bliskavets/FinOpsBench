import sqlite3
from pathlib import Path
from typing import List

"""
A collection of high-level helper utilities ("tools") that expose just enough
information from the underlying synthetic_finance.db database for an agent to
answer the question.  No direct SQL access is exposed to the agent – the logic
is wrapped inside these curated functions.

Current schema snapshot (for reference only – **do not rely on it in the
prompt**):

    production_estimates(area TEXT PRIMARY KEY, volume_mmbbl REAL)
    reserve_percentages(reserve_type TEXT PRIMARY KEY,
                        percentage REAL,
                        as_of_date TEXT)

All functions raise ValueError with a human-readable message when the requested
information is not available so that the agent can handle failures.
"""

_DB_PATH = Path("synthetic_finance.db")


def _get_connection():
    """Return a read-only connection to the SQLite database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic_finance.db database file was not found. Make sure "
            "`synthetic_db_generator.py` has been executed first."
        )
    # Using URI mode to open readonly; prevents accidental writes.
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Production-related tools
# ---------------------------------------------------------------------------

def list_production_areas() -> List[str]:
    """Return a list of geographic areas for which 2005 oil production volumes were estimated."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT area FROM production_estimates ORDER BY area ASC;")
        rows = [row[0] for row in cur.fetchall()]
    if not rows:
        raise ValueError("No production areas found in the database.")
    return rows


def get_area_oil_volume(area: str) -> float:
    """Return the 2005 forecast oil production volume (in mmbbls) for the given area.

    Parameters
    ----------
    area : str
        One of the areas returned by `list_production_areas()` (case insensitive).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT volume_mmbbl FROM production_estimates WHERE lower(area)=lower(?);",
            (area,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Area '{area}' not found in production estimates.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Reserves-related tools
# ---------------------------------------------------------------------------

def get_reserve_percentage(reserve_type: str, *, as_of_date: str = "2004-12-31") -> float:
    """Return the percentage of production estimated to come from the specified reserve type.

    This tool currently supports the reserve type "proved" for the date
    2004-12-31. It can be easily extended for additional reserve snapshots in
    the augmented environment.

    Parameters
    ----------
    reserve_type : str
        Reserve classification (e.g. "proved", "probable"). Case insensitive.
    as_of_date : str, optional
        ISO date string specifying the snapshot date. Defaults to "2004-12-31".
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT percentage FROM reserve_percentages
            WHERE lower(reserve_type)=lower(?) AND as_of_date=?;
            """,
            (reserve_type, as_of_date),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No percentage found for reserve type '{reserve_type}' on {as_of_date}."
        )
    return float(row[0])
