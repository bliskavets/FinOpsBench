import os
import sqlite3
from typing import List, Tuple, Optional

# ============================================================================
# Internal helpers
# ============================================================================

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return read-only connection to the augmented synthetic DB."""
    uri_path = f"file:{os.path.abspath(_DB_PATH)}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


# Convenience helpers to translate human readable inputs into internal ids

def _get_geo_id(cur: sqlite3.Cursor, geography: str) -> int:
    cur.execute("SELECT id FROM geographies WHERE LOWER(name)=LOWER(?);", (geography,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown geography '{geography}'")
    return row[0]


def _get_channel_id(cur: sqlite3.Cursor, channel: str) -> int:
    cur.execute("SELECT id FROM channels WHERE LOWER(name)=LOWER(?);", (channel,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown channel '{channel}'")
    return row[0]


# ============================================================================
# Public tool functions (these are what the agent will see)
# ============================================================================

def list_reporting_dates_for_channel(channel: str) -> List[str]:
    """Return all distinct `as_of` dates that have records for the given channel.

    Example
    -------
    >>> list_reporting_dates_for_channel("wholesale")
    ['2010-04-03', '2011-04-02']
    """
    with _get_connection() as con:
        cur = con.cursor()
        channel_id = _get_channel_id(cur, channel)
        cur.execute(
            "SELECT DISTINCT as_of FROM door_counts WHERE channel_id=? ORDER BY as_of;",
            (channel_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_door_count(channel: str, geography: str, as_of: str) -> int:
    """Return the number of doors for a geo / channel on a specific date.

    Parameters
    ----------
    channel : str
        Channel name, e.g. "wholesale", "retail".
    geography : str
        Geography name, e.g. "united states and canada".
    as_of : str
        Reporting date in ISO format (YYYY-MM-DD).
    """
    with _get_connection() as con:
        cur = con.cursor()
        channel_id = _get_channel_id(cur, channel)
        geo_id = _get_geo_id(cur, geography)
        cur.execute(
            """
            SELECT doors
            FROM door_counts
            WHERE channel_id=? AND geo_id=? AND as_of=?;
            """,
            (channel_id, geo_id, as_of),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data for channel='{channel}', geography='{geography}', as_of='{as_of}'."
            )
        return row[0]


def get_total_doors_for_channel(channel: str, as_of: str) -> int:
    """Return total doors across all geographies for a channel on a given date."""
    with _get_connection() as con:
        cur = con.cursor()
        channel_id = _get_channel_id(cur, channel)
        cur.execute(
            "SELECT SUM(doors) FROM door_counts WHERE channel_id=? AND as_of=?;",
            (channel_id, as_of),
        )
        (total,) = cur.fetchone()
        if total is None:
            raise ValueError(f"No totals available for channel '{channel}' on '{as_of}'.")
        return total


def get_total_doors_all_channels(as_of: str) -> int:
    """Return total doors across ALL channels and geographies for a given date.

    This tool is intentionally broader than needed for the task and may lead
    an agent astray if used without care.
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT SUM(doors) FROM door_counts WHERE as_of=?;", (as_of,))
        (total,) = cur.fetchone()
        if total is None:
            raise ValueError(f"No data for date '{as_of}'.")
        return total


def compute_percentage(numerator: int, denominator: int, round_to_int: bool = True) -> str:
    """Utility function to convert two integers into a percentage string.

    If `round_to_int` is True (default) the result is rounded to the nearest
    whole percent and returned with a trailing '%' sign.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must not be zero when computing percentage.")
    pct = (numerator / denominator) * 100
    pct_final = round(pct) if round_to_int else pct
    return f"{pct_final}%" if round_to_int else f"{pct_final}"


# Decoy helper – looks tempting but returns *latest* (chronologically max) data

def get_latest_wholesale_total() -> Tuple[str, int]:
    """Return the (date, total_doors) for the most recent wholesale record.

    This tool returns 2011 data which is *not* relevant to the question.
    It exists to increase the environment's difficulty.
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT as_of, SUM(doors) as total
            FROM door_counts dc
            JOIN channels c ON c.id = dc.channel_id
            WHERE LOWER(c.name) = 'wholesale'
            GROUP BY as_of
            ORDER BY as_of DESC
            LIMIT 1;
            """
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Wholesale data missing from DB.")
        return row[0], row[1]


# What we export for agent usage
__all__: Tuple[str, ...] = (
    "list_reporting_dates_for_channel",
    "get_door_count",
    "get_total_doors_for_channel",
    "get_total_doors_all_channels",
    "compute_percentage",
    "get_latest_wholesale_total",
)
