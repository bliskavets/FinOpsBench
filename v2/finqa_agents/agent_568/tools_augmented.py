"""Augmented toolset for the synthetic finance environment.

These tools sit on top of the *augmented* SQLite database created by
`synthetic_db_generator_augmented.py`.  The schema is intentionally split
across multiple tables so that the agent often needs more than one tool
invocation (multi-hop) to arrive at the information required to answer a
query.

Tools are exposed as plain Python callables that can be used by the agent via
function-calling APIs.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

_DB_DEFAULT = Path("synthetic_finance.db")


def _get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:  # noqa: D401
    """Return a connection to the SQLite database (augmented version)."""
    if db_path is None:
        db_path = _DB_DEFAULT
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

# NOTE: The docstrings are *critical* for the agent to understand the intent
# of each tool.  Please keep them concise and human-readable.


def fetch_stock_id_by_symbol(symbol: str, db_path: Optional[str] = None) -> int:
    """Given a stock *symbol* (e.g. "DISCB"), return its internal numeric ID.

    The ID is stored in the `stocks` table and can be used with other tools
    that operate on IDs instead of symbols.  Raises `ValueError` when the
    symbol does not exist.
    """
    conn = _get_connection(Path(db_path) if db_path else None)
    cur = conn.cursor()
    cur.execute("SELECT id FROM stocks WHERE LOWER(symbol) = LOWER(?)", (symbol,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown stock symbol: {symbol}")
    return int(row[0])



def fetch_cumulative_value_for_stock_id(stock_id: int, price_date: str, db_path: Optional[str] = None) -> float:
    """Return the cumulative TSR *value* for a given stock *id* on *price_date*.

    Parameters
    ----------
    stock_id : int
        The internal ID obtained via `fetch_stock_id_by_symbol`.
    price_date : str
        ISO date string in the form YYYY-MM-DD.
    """
    conn = _get_connection(Path(db_path) if db_path else None)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cumulative_value
          FROM stock_index_values
         WHERE stock_id = ? AND price_date = ?
        """,
        (stock_id, price_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No cumulative value for stock_id {stock_id} on {price_date}"  # noqa: E501
        )
    return float(row[0])



def calculate_percentage_return(start_value: float, end_value: float) -> float:
    """Compute percentage change between *start_value* and *end_value*.

    The formula is `(end - start) / start * 100`.  The result is rounded to
    two decimal places.  A `ZeroDivisionError` is raised when `start_value`
    equals zero.
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero when computing percentage return")
    pct = (end_value - start_value) / start_value * 100
    return round(pct, 2)


# ---------------------------------------------------------------------------
# Supplementary / potentially misleading tools ("noise")
# ---------------------------------------------------------------------------
# The following helpers expose data that *may* look useful but are not
# required to solve the current question.  They are included to increase the
# branching factor for the agent and hence the challenge.


def fetch_stock_series(symbol: str, db_path: Optional[str] = None) -> Optional[str]:
    """Return the share *series* (e.g. "Series B") for the given stock symbol."""
    conn = _get_connection(Path(db_path) if db_path else None)
    cur = conn.cursor()
    cur.execute("SELECT series FROM stocks WHERE LOWER(symbol)=LOWER(?)", (symbol,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None



def list_all_stock_symbols(db_path: Optional[str] = None) -> List[str]:
    """Return a list of every stock symbol stored in the database."""
    conn = _get_connection(Path(db_path) if db_path else None)
    cur = conn.cursor()
    cur.execute("SELECT symbol FROM stocks ORDER BY symbol")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows



def fetch_market_index_value(index_name: str, price_date: str, db_path: Optional[str] = None) -> float:
    """Retrieve cumulative value for a *market index* (e.g. "S&P 500")."""
    conn = _get_connection(Path(db_path) if db_path else None)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT miv.cumulative_value
          FROM market_index_values AS miv
          JOIN market_indices AS mi ON mi.id = miv.index_id
         WHERE LOWER(mi.name) = LOWER(?) AND miv.price_date = ?
        """,
        (index_name, price_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No value for index '{index_name}' on {price_date}")
    return float(row[0])


# Expose in __all__ so that star-imports in the plan file pick up only the
# intended symbols
__all__ = [
    "fetch_stock_id_by_symbol",
    "fetch_cumulative_value_for_stock_id",
    "calculate_percentage_return",
    # supplementary tools
    "fetch_stock_series",
    "list_all_stock_symbols",
    "fetch_market_index_value",
]
