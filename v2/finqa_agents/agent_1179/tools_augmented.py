"""tools_augmented.py
Extended tool set backed by the augmented synthetic_finance.db created by
synthetic_db_generator_augmented.py.  The main objective is to give an agent a
rich yet *indirect* interface to the information that is necessary to solve the
question while also exposing plenty of extra / distracting functionality.

The agent can no longer jump directly from the textual series description to
historical prices.  Instead, it should typically perform three (or more) hops:
   1) map a *text* description (e.g. "series c") to its quoted *symbol*
   2) resolve that *symbol* to the internal *security_id* used in the DB
   3) fetch one or more price points via the security_id

High-level helper tools that compute returns in a single call are **not**
provided to encourage multi-step reasoning.  Nevertheless, a few convenience
wrappers (e.g. `calculate_simple_return`) exist and can be used by the reference
solution.  Several additional utilities that are *irrelevant* to the main task
(dividend data, listing searches, …) are included to increase the search space
and the potential for distraction.
"""

import sqlite3
from functools import lru_cache
from typing import List, Optional, Tuple, Dict
import math

DB_PATH = "synthetic_finance.db"  # Path expected by the evaluation harness

###############################################################################
# Internal helpers
###############################################################################

@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached, **read-only** connection to the SQLite DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, check_same_thread=False)

###############################################################################
# 1) Text  ↦  symbol   mapping layer (multi-hop indirection part 1)
###############################################################################

_SERIES_TO_SYMBOL: Dict[str, str] = {
    "series a": "DISCA",
    "series b": "DISCB",
    "series c": "DISCK",
}

_INDEX_TO_SYMBOL: Dict[str, str] = {
    "s&p 500": "SP500",
    "dow jones": "DJI",
    "nasdaq-100": "NDX",
}

def get_symbol_for_series(series_name: str) -> Optional[str]:
    """Translate a share-class descriptor (e.g. *series c*) into its quoted
    symbol (e.g. *DISCK*).
    Returns *None* if the mapping is unknown."""
    return _SERIES_TO_SYMBOL.get(series_name.strip().lower())

def get_symbol_for_index(index_name: str) -> Optional[str]:
    """Translate an equity index name (e.g. *S&P 500*) into the internal symbol
    we use in the DB (e.g. *SP500*).  Returns *None* if the index is unknown."""
    return _INDEX_TO_SYMBOL.get(index_name.strip().lower())

###############################################################################
# 2) symbol ↦ security_id mapping layer (multi-hop indirection part 2)
###############################################################################

def get_security_id(symbol: str) -> Optional[int]:
    """Return the *security_id* (primary-key) for *symbol* as stored in the
    *securities* table.  Returns *None* if the symbol is not in the DB."""
    conn = _get_connection()
    cur = conn.execute("SELECT id FROM securities WHERE symbol = ?", (symbol.upper(),))
    row = cur.fetchone()
    return None if row is None else int(row[0])

###############################################################################
# 3) Core market-data retrieval utilities
###############################################################################

def get_closing_price(security_id: int, trade_date: str) -> Optional[float]:
    """Return the closing price for *security_id* on *trade_date* (YYYY-MM-DD).
    Returns *None* if the record does not exist."""
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT close_price
          FROM daily_prices
         WHERE security_id = ?
           AND trade_date  = ?
        """,
        (security_id, trade_date),
    )
    row = cur.fetchone()
    return None if row is None else float(row[0])

def list_prices_between(security_id: int, start_date: str, end_date: str) -> List[Tuple[str, float]]:
    """Return all (date, close_price) tuples between the inclusive *start_date*
    and *end_date* ordered ascending by date."""
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT trade_date, close_price
          FROM daily_prices
         WHERE security_id = ?
           AND trade_date BETWEEN ? AND ?
      ORDER BY trade_date ASC
        """,
        (security_id, start_date, end_date),
    )
    return [(d, float(p)) for d, p in cur.fetchall()]

###############################################################################
# 4) Thin analytical helper (optional convenience) – still requires multiple hops
###############################################################################

def calculate_simple_return(security_id: int, start_date: str, end_date: str) -> Optional[float]:
    """Compute the simple return (percentage change) between *start_date* and
    *end_date* for *security_id*.  If either price is missing, *None* is
    returned."""
    p_start = get_closing_price(security_id, start_date)
    p_end   = get_closing_price(security_id, end_date)
    if p_start is None or p_end is None:
        return None
    return (p_end - p_start) / p_start

###############################################################################
# 5) Extra / distracting utilities not required for the correct plan
###############################################################################

def get_dividend(security_id: int, ex_date: str) -> Optional[float]:
    """Return the cash dividend per share for *security_id* on the given
    *ex_date*.  Usually irrelevant to the current question but potentially part
    of other tasks."""
    conn = _get_connection()
    cur = conn.execute(
        "SELECT amount FROM dividends WHERE security_id = ? AND ex_date = ?",
        (security_id, ex_date),
    )
    row = cur.fetchone()
    return None if row is None else float(row[0])

def list_all_securities_by_type(sec_type: str) -> List[str]:
    """Return a list of all symbols whose *type* column matches *sec_type*
    (case-insensitive).  Helpful as a distraction or exploration tool."""
    conn = _get_connection()
    cur = conn.execute(
        "SELECT symbol FROM securities WHERE LOWER(type) = LOWER(?) ORDER BY symbol ASC",
        (sec_type,),
    )
    return [r[0] for r in cur.fetchall()]

###############################################################################
# The public __all__ ensures that the evaluation harness / agent imports only
# the intended symbols.
###############################################################################

__all__ = [
    # Mapping layer
    "get_symbol_for_series",
    "get_symbol_for_index",
    "get_security_id",
    # Price data access
    "get_closing_price",
    "list_prices_between",
    # Simple analytics
    "calculate_simple_return",
    # Misc / noise
    "get_dividend",
    "list_all_securities_by_type",
]
