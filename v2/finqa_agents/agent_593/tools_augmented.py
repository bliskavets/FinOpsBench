"""tools_augmented.py
Augmented toolset exposing **higher-level** finance-domain utilities that sit
on top of the richer schema produced by *synthetic_db_generator_augmented.py*.

Only abstractions are exposed – no raw SQL should be necessary for the agent.
The tools are intentionally designed so that answering the core question
requires multiple hops:

1. Translate ticker → internal company id (and some metadata).
2. Discover the exchange(s) on which the stock traded on a specific date.
3. Fetch the closing price for that (symbol, exchange, date) triple.
4. Translate a human description of a *holder category* (e.g. "record") → id.
5. Fetch the holders-of-record count for (symbol, category, date).
6. (Optionally) Multiply price × holders to obtain a formatted market value.

The agent **could** do the multiplication by itself, but we also expose a
helper that performs the arithmetic so that exploration of the DB is clearly
separated from numerical computation.
"""

from __future__ import annotations

import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as public tools)
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default path expected by the harness


@lru_cache(maxsize=1)
def _get_conn() -> sqlite3.Connection:  # pragma: no cover – connection singleton
    conn = sqlite3.connect(DB_PATH)
    # Convenience: return rows as dict-like objects so callers can use column names.
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def company_overview(symbol: str) -> Dict[str, str]:
    """Return basic metadata for *symbol*.

    Example
    -------
    >>> company_overview("MKTX")
    {'id': 1, 'symbol': 'MKTX', 'name': 'MarketAxess Holdings Inc.'}
    """
    cur = _get_conn().cursor()
    cur.execute("SELECT id, symbol, name FROM companies WHERE symbol = ?", (symbol,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown ticker symbol: {symbol}")
    return {"id": row["id"], "symbol": row["symbol"], "name": row["name"]}


def list_exchanges_for_date(symbol: str, date: str) -> List[str]:
    """Return all exchanges on which *symbol* has a *closing_price* entry for *date*.

    To force a mild multi-hop, the caller first discovers the exchange name(s)
    for the trading day, then chooses one for a subsequent *get_closing_price* call.
    """
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT DISTINCT e.name
        FROM stock_prices sp
        JOIN companies c   ON c.id = sp.company_id
        JOIN exchanges e   ON e.id = sp.exchange_id
        WHERE c.symbol = ? AND sp.date = ?
        """,
        (symbol, date),
    )
    return [r[0] for r in cur.fetchall()]


def get_closing_price(symbol: str, exchange_name: str, date: str) -> float:
    """Return the *closing_price* for (*symbol*, *exchange*, *date*).

    Raises
    ------
    ValueError if no such row exists.
    """
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT sp.closing_price
        FROM stock_prices sp
        JOIN companies c ON c.id = sp.company_id
        JOIN exchanges e ON e.id = sp.exchange_id
        WHERE c.symbol = ? AND e.name = ? AND sp.date = ?
        LIMIT 1
        """,
        (symbol, exchange_name, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No closing price for {symbol} on {exchange_name} at {date}"
        )
    return float(row["closing_price"])


def holder_category_id(description: str) -> int:
    """Return the internal id for a holder *category* (e.g. 'record', 'beneficial')."""
    cur = _get_conn().cursor()
    cur.execute("SELECT id FROM holders_categories WHERE description = ?", (description,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown holder category description: {description}")
    return int(row["id"])


def get_holders_count(symbol: str, category_description: str, date: str) -> int:
    """Return *holders_count* for (*symbol*, *category_description*, *date*)."""
    # First resolve mapping steps – adds an extra hop for agents if they choose.
    cat_id = holder_category_id(category_description)
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT hr.holders_count
        FROM holders_registry hr
        JOIN companies c ON c.id = hr.company_id
        WHERE c.symbol = ? AND hr.category_id = ? AND hr.date = ?
        LIMIT 1
        """,
        (symbol, cat_id, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No holders data for {symbol} (category={category_description}) on {date}"
        )
    return int(row["holders_count"])


def compute_market_value(price: float | Decimal, holders: int) -> str:
    """Return formatted market value string ``'$ 1234.56'``.

    The computation is precise to two decimal places, rounded half-up.
    """
    price_dec = Decimal(str(price)) if not isinstance(price, Decimal) else price
    holders_dec = Decimal(holders)
    value = (price_dec * holders_dec).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"$ {value}"


# ---------------------------------------------------------------------------
# Additional *distractor* tools – these are usable but not required to solve
# the main task.  They increase the action space for an RL-style agent and
# can serve as red herrings.
# ---------------------------------------------------------------------------

def average_monthly_price(symbol: str, year: int, month: int, exchange_name: str | None = None) -> float:
    """Return the average closing price for *symbol* in the specified month.

    If *exchange_name* is given, restrict to that exchange; otherwise aggregate
    across all exchanges.
    """
    cur = _get_conn().cursor()
    month_str = f"{year:04d}-{month:02d}-%"  # e.g. '2015-02-%'
    query = (
        "SELECT AVG(sp.closing_price) FROM stock_prices sp "
        "JOIN companies c ON c.id = sp.company_id "
        "JOIN exchanges e ON e.id = sp.exchange_id "
        "WHERE c.symbol = ? AND sp.date LIKE ?"
    )
    params: List = [symbol, month_str]
    if exchange_name is not None:
        query += " AND e.name = ?"
        params.append(exchange_name)
    cur.execute(query, params)
    avg_val = cur.fetchone()[0]
    if avg_val is None:
        raise ValueError("No price data for given parameters")
    return float(avg_val)


def list_all_symbols() -> List[str]:
    """Return every ticker symbol present in the DB.
    (Pure exploration helper – not needed for the target answer.)"""
    cur = _get_conn().cursor()
    cur.execute("SELECT symbol FROM companies ORDER BY symbol")
    return [r[0] for r in cur.fetchall()]
