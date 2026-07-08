"""tools_augmented.py
-------------------------------------------------------------------
High-level abstractions that sit *on top* of the augmented synthetic
finance database produced by `synthetic_db_generator_augmented.py`.
All helper functions defined here are meant to be consumed by an agent
via tool-calling.  Direct SQL access is deliberately hidden so that the
agent must reason through several hops to reach the final answer.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

_DB_PATH = Path("synthetic_finance.db")


# --------------------------- internal helpers --------------------------- #


def _ensure_connection() -> sqlite3.Connection:
    """Return a singleton *read-only* connection to the SQLite DB."""
    global _CONN  # type: ignore  # pylint: disable=global-statement,invalid-name
    try:
        return _CONN  # type: ignore  # noqa: F821
    except NameError:  # first import – create connection
        if not _DB_PATH.exists():
            raise FileNotFoundError(
                f"Expected database at '{_DB_PATH.resolve()}', run synthetic_db_generator_augmented.py first."
            )
        # immutable=1 opens DB read-only if SQLite ≥ 3.22
        _CONN = sqlite3.connect(f"file:{_DB_PATH}?mode=ro&immutable=1", uri=True)  # type: ignore  # noqa: E501
        _CONN.row_factory = sqlite3.Row
        return _CONN


# --------------------------- TOOL FUNCTIONS --------------------------- #


def list_trade_type_codes() -> List[Dict[str, Any]]:
    """Return all trade types with their code and human description.

    Example return value::
        [
            {"type_code": "PUR", "description": "Open-market purchase of common shares"},
            {"type_code": "REI", "description": "Re-issue of treasury shares"},
            ...
        ]
    """
    cur = _ensure_connection().execute("SELECT type_code, description FROM trade_type_lookup ORDER BY type_code")
    return [{"type_code": row["type_code"], "description": row["description"]} for row in cur]


def get_trade_type_code(search_term: str) -> str:
    """Lookup the *type_code* in *trade_type_lookup* whose description
    contains the given *search_term* (case-insensitive).  Returns the first
    match or raises *ValueError* if none found.

    Intended usage: the agent can search for keywords like "purchase" or
    "re-issue" to discover the relevant type code (e.g., "PUR", "REI").
    """
    cur = _ensure_connection().execute(
        """
        SELECT type_code
        FROM trade_type_lookup
        WHERE lower(description) LIKE '%' || lower(?) || '%'
        """,
        (search_term,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No trade type found that matches '{search_term}'.")
    return row["type_code"]


def list_trade_amounts(year: int, type_code: str) -> List[float]:
    """Return a list of *amount_millions* values for all trade events that
    match *year* and *type_code*.

    Example::
        list_trade_amounts(2018, "PUR")  ->  [1.7, 4.2, 3.6, ...]
    """
    cur = _ensure_connection().execute(
        """
        SELECT amount_millions
        FROM trade_events
        WHERE year = ? AND type_code = ?
        ORDER BY event_id
        """,
        (year, type_code),
    )
    return [row["amount_millions"] for row in cur]


def sum_amounts(amounts: List[float]) -> float:
    """Pure helper that simply returns the sum of the numeric list *amounts*.

    Even though Python's built-in *sum()* could be called directly, making it
    a *tool* enforces an additional hop for an agent, lengthening the
    reasoning chain.
    """
    return round(sum(amounts), 4)  # keep a few decimals for safety


# --------------------------- NOISE / DISTRACTION TOOLS --------------------------- #


def get_preferred_authorised_shares(year: int) -> float:
    """Return the number of *authorised* preferred shares (in millions) for
    *year*.  This information is **irrelevant** for the main question but may
    distract a naive agent.
    """
    cur = _ensure_connection().execute(
        "SELECT authorised_millions FROM share_authorisations WHERE year = ? AND share_class = 'PREFERRED'",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No preferred authorisation record for year {year}.")
    return row["authorised_millions"]


def get_daily_close_price(price_date: str) -> float:
    """Return the closing share price on *price_date* (ISO YYYY-MM-DD).
    Purely noise; not needed for correct answer.
    """
    cur = _ensure_connection().execute(
        "SELECT close_price FROM daily_stock_price WHERE price_date = ?",
        (price_date,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No price data for date {price_date}.")
    return row["close_price"]


# Exported names for * from import
__all__ = [
    "list_trade_type_codes",
    "get_trade_type_code",
    "list_trade_amounts",
    "sum_amounts",
    # noise tools
    "get_preferred_authorised_shares",
    "get_daily_close_price",
]