"""Tools for retrieving segment sales and FX information from the synthetic
SQLite database.  These tools are the only interface an agent will have to the
data – there is **no direct SQL access**.  Each tool is intentionally narrow in
scope so that an agent needs several steps (multiple tool invocations plus its
own reasoning) to derive the final answer.

Every tool connects read-only to the SQLite database created by
`synthetic_db_generator.py` (default name: `synthetic_finance.db`).  A different
path can be supplied if the DB is stored elsewhere.
"""
from pathlib import Path
import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# Internal helper (not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple, db_path: Path) -> Optional[float]:
    """Execute *query* expecting a single value.  Returns None if no row found."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_reported_net_sales(segment_name: str, year: int, db_path: str = "synthetic_finance.db") -> Optional[float]:
    """Return the *reported* net sales (in millions) for the given business
    *segment_name* and *year*.

    Example use-case:  An analyst wants to know the headline sales figure that
    a company disclosed for a given segment and year.
    """
    db_path = Path(db_path)
    return _fetch_one(
        "SELECT net_sales_mil FROM segments_sales WHERE segment_name = ? AND year = ?;",
        (segment_name, year),
        db_path,
    )


def get_previous_year_sales(segment_name: str, year: int, db_path: str = "synthetic_finance.db") -> Optional[float]:
    """Return the net sales (in millions) for *segment_name* in the **preceding**
    year relative to *year* provided.  If the previous year's row does not
    exist, returns None.

    An agent can chain this with other tools to calculate growth rates or to
    quantify the impact of FX expressed as a % of the prior year.
    """
    db_path = Path(db_path)
    prev_year = year - 1
    return _fetch_one(
        "SELECT net_sales_mil FROM segments_sales WHERE segment_name = ? AND year = ?;",
        (segment_name, prev_year),
        db_path,
    )


def get_fx_pct_of_previous_year(segment_name: str, year: int, db_path: str = "synthetic_finance.db") -> Optional[float]:
    """Return the foreign-currency translation benefit expressed as a decimal
    fraction of the **previous year's** sales for *segment_name* and *year*.

    For example, if the narrative says that FX added +2 % to the 2008 figure
    relative to 2007, this tool would return 0.02 for (segment_name, 2008).
    The agent must then translate this into an absolute amount by multiplying
    by the previous year's sales – possibly obtained via
    `get_previous_year_sales`.
    """
    db_path = Path(db_path)
    return _fetch_one(
        "SELECT fx_pct_of_prev_year FROM segments_fx_impact WHERE segment_name = ? AND year = ?;",
        (segment_name, year),
        db_path,
    )


# Handy list for automated discovery
__all__ = [
    "get_reported_net_sales",
    "get_previous_year_sales",
    "get_fx_pct_of_previous_year",
]