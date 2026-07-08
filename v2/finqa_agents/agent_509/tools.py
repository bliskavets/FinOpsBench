import os
import sqlite3
from typing import Union

# All tools operate on the same SQLite file.  The filename is fixed in the
# instructions and in the database-generator script, so we hard-code it here.
_DB_FILE = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper (internal) – open the DB read-only.  The helper is *not* exported as a
# tool, it merely removes duplication in the public tool implementations.
# ---------------------------------------------------------------------------

def _query_single_supply(year: int, market: str) -> int:
    """Return the berth-supply figure for *year*/*market* from the database."""
    if market not in {"global", "north_america"}:
        raise ValueError("market must be either 'global' or 'north_america'")

    conn = sqlite3.connect(f"file:{_DB_FILE}?mode=ro", uri=True)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT supply
          FROM berth_supply
         WHERE year   = ?
           AND market = ?
        """,
        (year, market),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise KeyError(f"No berth-supply data for year={year}, market={market}")
    return row[0]


# ---------------------------------------------------------------------------
# Public tools – these are visible to the agent.
# ---------------------------------------------------------------------------

def get_global_berth_supply(year: int) -> int:
    """Return the weighted-average supply of berths marketed *globally* in the
    given *year*.
    """
    return _query_single_supply(year, "global")


def get_north_america_berth_supply(year: int) -> int:
    """Return the weighted-average supply of berths marketed in *North America*
    in the given *year*.
    """
    return _query_single_supply(year, "north_america")


def calculate_percentage(part: Union[int, float], whole: Union[int, float]) -> float:
    """Return *part* as a percentage of *whole* (e.g. 50 / 200 → 25.0).  The
    result is **not** rounded – an agent may decide what rounding policy to use.
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' argument must not be zero")
    return (part / whole) * 100.0


def round_to_whole(number: Union[int, float]) -> int:
    """Round *number* to the nearest whole integer (standard ROUND-HALF-EVEN).
    This is useful when a published statistic is expressed as a whole-percent.
    """
    return int(round(number))