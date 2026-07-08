"""Finance domain – Dividend-related helper tools
-------------------------------------------------
A curated set of read-only helper functions that expose the **minimum level of
abstraction** an agent will need to eventually answer the target question:

    For how many common stock shares did the company pay dividends in 2012
    (in millions)?

The tools purposely **hide the underlying SQL details**; every call opens the
SQLite database, runs a parameterised query and returns a plain-Python object.

The agent is expected to make *multiple* tool calls and combine their results
arithmetically to derive the final answer.

Schema recap (see `synthetic_db_generator.py`)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    per_share_dividends(fiscal_year, quarter, per_share_amount_usd)
    total_dividends   (fiscal_year PRIMARY KEY, total_dividends_millions_usd)

Only fiscal-year 2012 data have been populated so far.
"""

from pathlib import Path
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _connect():
    """Return a read-only SQLite connection to the synthetic DB."""
    # `uri=True` + `mode=ro` guarantees we will not mutate the DB from a tool.
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1 – Fetch the aggregate dividends declared (in millions USD)
# ---------------------------------------------------------------------------

def get_total_dividends_declared(fiscal_year: int) -> float:
    """Return the *aggregate* dividends declared for the given fiscal year.

    Parameters
    ----------
    fiscal_year : int
        Four-digit fiscal year (e.g., 2012)

    Returns
    -------
    float
        The total dividends *in millions of USD*.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_dividends_millions_usd
              FROM total_dividends
             WHERE fiscal_year = ?
            """,
            (fiscal_year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No aggregate dividend data for fiscal year {fiscal_year}")
    return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 2 – List all quarters that have a dividend entry for the year
# ---------------------------------------------------------------------------

def list_dividend_quarters(fiscal_year: int) -> List[int]:
    """Return a list of quarter numbers (1-4) for which per-share dividends exist.

    This allows an agent to first *discover* which quarters had dividends and
    then call another tool to obtain each per-share amount – thereby enforcing
    a multi-hop reasoning path.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT quarter
              FROM per_share_dividends
             WHERE fiscal_year = ?
          ORDER BY quarter
            """,
            (fiscal_year,),
        )
        quarters = [int(q) for (q,) in cur.fetchall()]
    if not quarters:
        raise ValueError(f"No per-share dividend rows for fiscal year {fiscal_year}")
    return quarters


# ---------------------------------------------------------------------------
# TOOL 3 – Fetch the per-share dividend for a specific quarter
# ---------------------------------------------------------------------------

def get_quarterly_dividend_per_share(fiscal_year: int, quarter: int) -> float:
    """Return the dividend *per share in USD* declared for a specific quarter.

    The agent can loop over the quarters returned by `list_dividend_quarters`
    and sum up the per-share amounts.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT per_share_amount_usd
              FROM per_share_dividends
             WHERE fiscal_year = ? AND quarter = ?
            """,
            (fiscal_year, quarter),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No per-share dividend found for FY {fiscal_year}, quarter {quarter}"
        )
    return float(row[0])


__all__ = [
    "get_total_dividends_declared",
    "list_dividend_quarters",
    "get_quarterly_dividend_per_share",
]