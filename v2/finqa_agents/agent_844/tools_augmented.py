import sqlite3
from typing import List

"""
A richer set of helper functions ("tools") that sit on top of the augmented
synthetic database produced by `synthetic_db_generator_augmented.py`.

The goal is to expose *atomic* operations only, forcing a reasoning engine to
chain several tool invocations to reach the final answer.

Schema recap
------------
channels(id PK, name UNIQUE)
annual_total_volume(year PK, total_volume)
annual_channel_volume(year, channel_id, volume)
"""

_DB_PATH = "synthetic_finance.db"  # default location


def _open_connection():
    """Open the SQLite DB in read-only mode so the tools remain side-effect free."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
#                         LOW-LEVEL DATABASE WRAPPERS
# ---------------------------------------------------------------------------

def list_channels() -> List[str]:
    """Return all channel names available in the database (e.g. 'hub', 'floor')."""
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM channels ORDER BY name ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_channel_id(channel_name: str) -> int:
    """Map *channel_name* to its internal numeric id.

    Raises ValueError if the channel does not exist.
    """
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM channels WHERE name = ?;", (channel_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown channel name: {channel_name!r}")
    return int(row[0])


def get_years_with_total_volume(start_year: int, end_year: int) -> List[int]:
    """Return all years in [start_year, end_year] that have total-volume data."""
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year FROM annual_total_volume
            WHERE year BETWEEN ? AND ?
            ORDER BY year ASC;
            """,
            (start_year, end_year),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_total_volume(year: int) -> float:
    """Retrieve the total trading volume for *year*."""
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_volume FROM annual_total_volume WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No total-volume record for year {year}")
    return float(row[0])


def get_channel_volume(year: int, channel_id: int) -> float:
    """Return the absolute trading volume executed via *channel_id* in *year*."""
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT volume
            FROM annual_channel_volume
            WHERE year = ? AND channel_id = ?;
            """,
            (year, channel_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No channel-volume record for channel_id={channel_id} in year={year}"
        )
    return float(row[0])

# ---------------------------------------------------------------------------
#                            NUMERIC HELPERS
# ---------------------------------------------------------------------------

def compute_ratio(numerator: float, denominator: float, as_percent: bool = True) -> float:
    """Compute *numerator / denominator* and, if *as_percent*, multiply by 100.

    The result is rounded to one decimal place to stabilise comparisons.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing a ratio.")
    ratio = numerator / denominator
    if as_percent:
        ratio *= 100.0
    return round(ratio, 1)


def compute_average(values: List[float]) -> float:
    """Return the arithmetic mean of *values*, rounded to 1 decimal place."""
    if not values:
        raise ValueError("Cannot compute average of an empty collection.")
    return round(sum(values) / len(values), 1)


# ---------------------------------------------------------------------------
#                        OPTIONAL CONVENIENCE (DISTRACTOR) TOOLS
# ---------------------------------------------------------------------------

def get_channel_volume_percentage(year: int, channel_name: str) -> float:
    """Direct helper that *might* tempt an agent to skip reasoning.

    Returns the percentage of *channel_name* volume w.r.t the year's total.
    Internally this simply combines atomic tools.  Provided mainly as a
    distractor; using the atomic tools is encouraged to keep the environment
    multi-hop.
    """
    cid = get_channel_id(channel_name)
    vol = get_channel_volume(year, cid)
    total = get_total_volume(year)
    return compute_ratio(vol, total, as_percent=True)


__all__ = [
    # Core discovery helpers
    "list_channels",
    "get_channel_id",
    "get_years_with_total_volume",
    "get_total_volume",
    "get_channel_volume",
    # Math helpers
    "compute_ratio",
    "compute_average",
    # Distractor / convenience
    "get_channel_volume_percentage",
]