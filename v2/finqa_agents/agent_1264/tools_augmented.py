import os
import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Configuration – where is the SQLite DB?
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

###############################################################################
# Internal DB helpers (not exposed to the agent)                              #
###############################################################################

def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Run *query* expecting a single row result. Returns the row tuple or
    ``None`` when no record was found."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple) -> List[tuple]:
    """Run *query* and return all resulting rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tools available to the agent                                         #
###############################################################################

# --------------------------------------------------------------------------- #
# Tools operating on `equity_revenue_breakdown`                               #
# --------------------------------------------------------------------------- #

def list_revenue_sources(year: int) -> List[str]:
    """Return a list with all revenue *source* labels recorded for *year*.

    Example:
        >>> list_revenue_sources(2017)
        ['net_revenues_from_equity_securities', 'dividends', 'fees']
    """
    rows = _fetch_all(
        "SELECT DISTINCT source FROM equity_revenue_breakdown WHERE year = ?;",
        (year,),
    )
    return [r[0] for r in rows]


def get_revenue_amount(year: int, source: str) -> float:
    """Return the *amount_billion* figure for the given revenue *source* and
    *year*.

    Raises ``ValueError`` when the (year, source) combination does not exist.
    """
    row = _fetch_one(
        "SELECT amount_billion FROM equity_revenue_breakdown WHERE year = ? AND source = ?;",
        (year, source),
    )
    if row is None:
        raise ValueError(f"No revenue record for year {year} with source '{source}'.")
    return float(row[0])

# --------------------------------------------------------------------------- #
# Tools operating on `investments` / `investment_gains`                       #
# --------------------------------------------------------------------------- #

def list_investments_by_type(investment_type: str) -> List[int]:
    """Return *investment_id*s for all investments of the specified
    *investment_type* (e.g. "private_equity", "public_equity")."""
    rows = _fetch_all(
        "SELECT investment_id FROM investments WHERE investment_type = ?;",
        (investment_type,),
    )
    return [r[0] for r in rows]


def get_investment_name(investment_id: int) -> str:
    """Return the human-readable *name* of the investment entity specified by
    *investment_id*."""
    row = _fetch_one(
        "SELECT name FROM investments WHERE investment_id = ?;",
        (investment_id,),
    )
    if row is None:
        raise ValueError(f"Unknown investment_id {investment_id}.")
    return row[0]


def get_investment_gain(investment_id: int, year: int) -> float:
    """Return the *gain_billion* value for the given (investment_id, year)
    pair. A negative value represents a loss."""
    row = _fetch_one(
        "SELECT gain_billion FROM investment_gains WHERE investment_id = ? AND year = ?;",
        (investment_id, year),
    )
    if row is None:
        raise ValueError(
            f"No gain/loss data available for investment_id {investment_id} in year {year}."
        )
    return float(row[0])

# --------------------------------------------------------------------------- #
# Additional convenience / distractor tools                                   #
# --------------------------------------------------------------------------- #

def get_all_investment_types() -> List[str]:
    """Return every distinct *investment_type* present in the database. Mostly
    useful for exploration."""
    rows = _fetch_all("SELECT DISTINCT investment_type FROM investments;", tuple())
    return [r[0] for r in rows]
