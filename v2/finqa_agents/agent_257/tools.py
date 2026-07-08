import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import List, Dict, Union

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internal helpers
###############################################################################

@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached sqlite3 connection to the synthetic finance database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. Did you run the "
            f"database generator first?"
        )
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# Public tools exposed to the agent
###############################################################################


def get_depreciation_for_segment_year(segment: str, year: int) -> float:
    """
    Return the depreciation & amortisation amount (in millions of USD) for a
    specific geographic operating *segment* and *year*.

    Parameters
    ----------
    segment : str
        Name of the operating segment, e.g. "americas", "europe", "asia pacific".
        The match is case-insensitive but otherwise must be exact.
    year : int
        Fiscal year of interest (e.g. 2008).

    Returns
    -------
    float
        Depreciation & amortisation amount for the requested segment / year.
        The value is expressed in *millions* of U.S. dollars.
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT amount_mm
          FROM segment_depr_amort
         WHERE lower(segment) = lower(?)
           AND year = ?
        """,
        (segment, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No depreciation data found for segment '{segment}' in year {year}."
        )
    return float(row["amount_mm"])


def list_available_segments(year: Union[int, None] = None) -> List[str]:
    """
    List all geographic operating segments for which depreciation data exists.

    If *year* is provided, only segments having data for that year are listed.
    Otherwise, the union of all segments across years is returned.
    """
    conn = _get_connection()
    if year is None:
        cur = conn.execute("SELECT DISTINCT segment FROM segment_depr_amort")
    else:
        cur = conn.execute(
            "SELECT DISTINCT segment FROM segment_depr_amort WHERE year = ?", (year,)
        )
    return [row[0] for row in cur.fetchall()]


def sum_depreciation_for_segments(segments: List[str], year: int) -> float:
    """
    Return the *sum* of depreciation & amortisation for several segments within
    the same fiscal year.

    This is a convenience wrapper so the agent can obtain aggregated numbers in
    a single call instead of repeatedly invoking `get_depreciation_for_segment_year`.
    """
    if not segments:
        raise ValueError("Argument 'segments' must contain at least one segment name.")

    placeholders = ",".join(["?"] * len(segments))
    params = [s.lower() for s in segments] + [year]

    sql = (
        f"SELECT SUM(amount_mm) AS total_mm FROM segment_depr_amort "
        f"WHERE lower(segment) IN ({placeholders}) AND year = ?"
    )
    conn = _get_connection()
    cur = conn.execute(sql, params)
    result = cur.fetchone()["total_mm"]
    if result is None:
        raise ValueError(
            f"No matching depreciation data found for requested segments/year: {segments}, {year}."
        )
    return float(result)
