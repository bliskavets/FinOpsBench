import sqlite3
from typing import List, Optional, Tuple

"""###########################################################################
Augmented tool-library for the synthetic finance environment
-------------------------------------------------------------------------
All functions here are **callable tools** that an autonomous agent can use
when reasoning over the disclosure.  Internally they query the augmented
SQLite database produced by ``synthetic_db_generator_augmented.py``.

The design purposefully forces the agent to stitch together two-plus hops
in order to compute the required answer (average repurchase price).

• Step 1 – find the corporate-action *id* for the 2015 repurchase.
• Step 2 – fetch the associated cash and share components by that *id*.
• Step 3 – perform arithmetic locally (outside of this toolbox).

Additional, entirely optional helper routines expose other corporate data
(dividends, market prices, …) so that naïve agents might take detours.
###########################################################################"""

###############################################################################
# Internal helpers                                                            #
###############################################################################
_DB_PATH = "synthetic_finance.db"  # can be monkey-patched by external harness


def _connect():
    """Return a fresh connection to the SQLite DB (caller must close)."""
    return sqlite3.connect(_DB_PATH)


def _fetch_one(sql: str, params: Tuple) -> Optional[Tuple]:
    """Execute *sql* expecting a single row; return that row or ``None``."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchone()


def _fetch_all(sql: str, params: Tuple) -> List[Tuple]:
    """Execute *sql* and return *all* rows as a list of tuples."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()

###############################################################################
# Core tools (needed for the correct plan)                                    #
###############################################################################

def list_action_ids(year: int, action_type: str) -> List[int]:
    """Return *all* corporate-action IDs for the given year & type.

    Example
    -------
    >>> list_action_ids(2015, "repurchase")
    [17]  # the actual numeric ID may vary with DB generation
    """
    rows = _fetch_all(
        "SELECT id FROM corporate_actions WHERE year = ? AND action_type = ?;",
        (year, action_type.lower()),
    )
    return [r[0] for r in rows]


def get_buyback_cash_billion(action_id: int) -> float:
    """Return the *cash* component (in billions USD) of a share-repurchase."""
    row = _fetch_one(
        "SELECT amount_billion FROM buyback_cash WHERE action_id = ?;",
        (action_id,),
    )
    if row is None:
        raise ValueError(f"No cash record found for action_id={action_id}.")
    return float(row[0])


def get_buyback_shares_million(action_id: int) -> float:
    """Return the *share* component (in millions of shares) of a repurchase."""
    row = _fetch_one(
        "SELECT shares_million FROM buyback_shares WHERE action_id = ?;",
        (action_id,),
    )
    if row is None:
        raise ValueError(f"No share record found for action_id={action_id}.")
    return float(row[0])

###############################################################################
# Supplementary / distractor tools                                            #
###############################################################################

def get_dividend_cash_billion(year: int) -> float:
    """Cash (billions USD) paid as *dividends* in the specified year."""
    row = _fetch_one(
        "SELECT cash_billion FROM dividends WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"No dividend data for year {year}.")
    return float(row[0])


def get_dividend_per_share(year: int) -> float:
    """Return announced dividend per share (USD) for a given year."""
    row = _fetch_one(
        "SELECT per_share FROM dividends WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"No dividend per-share data for {year}.")
    return float(row[0])


def get_market_close_price(trade_date: str) -> float:
    """Return *closing* market price for the supplied YYYY-MM-DD date."""
    row = _fetch_one(
        "SELECT close FROM market_prices WHERE trade_date = ?;",
        (trade_date,),
    )
    if row is None:
        raise ValueError(f"No market price found for {trade_date}.")
    return float(row[0])
