"""tools.py

This module defines high-level, human friendly helper functions ("tools") that
an agent can call in order to retrieve data from the synthetic_finance.db
SQLite database and apply simple finance math needed to solve ROI–style
questions.

The available tools purposely form a multi-step path to the final answer – an
agent must first retrieve the two price points and then call a separate tool
that converts those two raw prices into the percentage return.  Splitting the
logic this way discourages a one-shot solution and promotes chain-of-thought
planning.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional

_DB_PATH = Path(__file__).with_suffix(".db").with_name("synthetic_finance.db")

###############################################################################
# Internal helpers (not exposed as tools)
###############################################################################

def _connect():
    """Return a *new* SQLite connection to the synthetic database."""
    return sqlite3.connect(_DB_PATH)


def _normalize_date(date_str: str) -> str:
    """Accepts either MM/DD/YY or YYYY-MM-DD and returns canonical YYYY-MM-DD."""
    date_str = date_str.strip()
    for fmt in ("%m/%d/%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(
        f"Could not parse date '{date_str}'. Expected MM/DD/YY or YYYY-MM-DD format."
    )


def _get_index_id(index_name: str) -> Optional[int]:
    """Translate a human friendly index name to its internal numeric id."""
    with _connect() as conn:
        cur = conn.execute(
            "SELECT id FROM indices WHERE LOWER(name)=LOWER(?)", (index_name.strip(),)
        )
        row = cur.fetchone()
        return row[0] if row else None

###############################################################################
# Public tools
###############################################################################

def list_available_indices() -> List[str]:
    """
    Return the list of index names that are stored in the synthetic_finance.db
    database.  Useful for exploration or validation steps.
    """
    with _connect() as conn:
        cur = conn.execute("SELECT name FROM indices ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_rebased_price(index_name: str, date: str) -> float:
    """
    Retrieve the cumulative-return *rebased* price for the given index on the
    specified date.

    Parameters
    ----------
    index_name : str
        Human readable name of the index, e.g. "s&p 500 index".
    date : str
        Either "MM/DD/YY" (e.g. "12/31/04") or ISO "YYYY-MM-DD".

    Returns
    -------
    float
        The rebased price value (e.g. 121.48).
    """
    iso_date = _normalize_date(date)
    idx_id = _get_index_id(index_name)
    if idx_id is None:
        raise ValueError(f"Unknown index '{index_name}'.")

    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT price
            FROM index_prices
            WHERE index_id=? AND price_date=?
            """,
            (idx_id, iso_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No price found for index '{index_name}' on date '{iso_date}'."
            )
        return float(row[0])


def calculate_return(initial_price: float, final_price: float) -> float:
    """
    Calculate the percentage return between two rebased price points.

    Parameters
    ----------
    initial_price : float
        Price at the time of purchase.
    final_price : float
        Price at the time of sale.

    Returns
    -------
    float
        Percentage gain/loss expressed as *positive* numbers for gains and
        *negative* for losses, e.g. 21.5 means +21.5 %.
    """
    if initial_price == 0:
        raise ZeroDivisionError("Initial price cannot be zero when computing ROI.")
    return (final_price - initial_price) / initial_price * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """
    Format a numeric percentage as a human-readable string with a trailing '%'.

    Example
    -------
    >>> format_percentage(21.487)
    '21.5%'
    """
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(value)

###############################################################################
# __all__ exposes only the actual tools an agent is expected to call.
###############################################################################

__all__ = [
    "list_available_indices",
    "get_rebased_price",
    "calculate_return",
    "format_percentage",
]