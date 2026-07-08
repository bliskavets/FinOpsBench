"""tools.py
A collection of high-level helper functions ("tools") that expose *just
enough* information about the share-repurchase data set for a reasoning
agent to derive the requested metric.  The tools deliberately do *not*
hand the final answer to the agent – the agent must combine the partial
pieces of information returned by several calls.

All tools speak in business-friendly terms (period labels, share counts,
prices) rather than raw SQL.  The underlying SQLite database file is
expected to be located at ``synthetic_finance.db`` in the current working
folder, which is exactly what the accompanying database generator
creates by default.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

DB_PATH = Path("synthetic_finance.db")


def _fetch_rows(query: str, params: Tuple | Dict | None = None) -> List[sqlite3.Row]:
    """Internal helper – run a read-only SQL query and return all rows."""
    if params is None:
        params = ()

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database file '{DB_PATH}' was not found. Make sure "
            "you have executed synthetic_db_generator.py first."
        )

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # access columns by name
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


# ----------------------------------------------------------------------
# Public tool functions – these are the only surface accessible to the
# agent.  They intentionally return primitives / small structures so the
# agent must perform additional reasoning steps.
# ----------------------------------------------------------------------

def list_all_repurchase_period_labels() -> List[str]:
    """Return *all* period labels that exist in the repurchase data set.

    Example result::
        [
            "Sep 30 2018 – Nov 3 2018",
            "Nov 4 2018 – Dec 1 2018",
            "Dec 2 2018 – Dec 29 2018",
        ]

    The ordering in the returned list corresponds to the chronological
    order as stored in the database (ascending by window_start date).
    """
    rows = _fetch_rows(
        "SELECT period_label FROM repurchase_periods ORDER BY window_start ASC"
    )
    return [row["period_label"] for row in rows]


def get_shares_purchased(period_label: str) -> int:
    """Return the total number of shares purchased during *one* period.

    Parameters
    ----------
    period_label : str
        The exact label as returned by ``list_all_repurchase_period_labels``.

    Returns
    -------
    int
        The number of shares (an integer of units, *not* in millions).
    """
    rows = _fetch_rows(
        """
        SELECT shares_purchased
        FROM   repurchase_periods
        WHERE  period_label = :label
        """,
        {"label": period_label},
    )
    if not rows:
        raise ValueError(f"Unknown period label: {period_label!r}")
    return int(rows[0]["shares_purchased"])


def get_average_price(period_label: str) -> float:
    """Return the weighted-average price paid per share for a period.

    Parameters
    ----------
    period_label : str
        The period label obtained from ``list_all_repurchase_period_labels``.

    Returns
    -------
    float
        Price in US dollars *per share* (includes only fractions of a cent
        when applicable).
    """
    rows = _fetch_rows(
        """
        SELECT average_price
        FROM   repurchase_periods
        WHERE  period_label = :label
        """,
        {"label": period_label},
    )
    if not rows:
        raise ValueError(f"Unknown period label: {period_label!r}")
    return float(rows[0]["average_price"])


# A small convenience function which is *not* strictly necessary for the
# final answer but may help an agent structure its reasoning.

def calculate_cash_outflow(period_label: str) -> float:
    """Compute *cash* spent in US dollars during a single period.

    The figure is simply: ``shares_purchased * average_price``.
    """
    shares = get_shares_purchased(period_label)
    price = get_average_price(period_label)
    return shares * price


# What symbols are exported when doing ``from tools import *``
__all__ = [
    "list_all_repurchase_period_labels",
    "get_shares_purchased",
    "get_average_price",
    "calculate_cash_outflow",
]
