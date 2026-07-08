#!/usr/bin/env python
"""
tools.py
---------
This module provides a *minimal* set of abstractions ("tools") that can be
composed to answer questions about CME Group Class B common‐stock share
counts that are stored in the synthetic SQLite database created by
``synthetic_db_generator.py``.

Only two tools are exposed so that useful information must be gathered in
multiple steps:

1. ``list_class_b_stock_classes`` – discover which Class B stock classes exist.
2. ``get_share_count``            – retrieve the share count for a specific
                                     Class B stock class and year.

Using just these two building blocks an agent (or the hand-written plan in the
next step) must first enumerate the relevant stock classes, then fetch each
share count, aggregate them and finally perform whatever higher-level
computation is required (e.g. calculating a percentage).

Direct, single-hop access to the *total* of Class B share counts is
*deliberately* not provided so that the task remains multi-step.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # relative path; generator writes here by default

@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a cached SQLite connection to the synthetic DB (read-only)."""
    # isolation_level=None makes the connection read-only for our purposes.
    conn = sqlite3.connect(_DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_class_b_stock_classes() -> List[str]:
    """Return a list of all distinct *Class B* stock-class names present in the
    database.

    Example return value::
        [
            "class b-1 common stock",
            "class b-2 common stock",
            "class b-3 common stock",
            "class b-4 common stock"
        ]
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT DISTINCT stock_class
        FROM capital_stock
        WHERE stock_class LIKE 'class b-%'
        ORDER BY stock_class;
        """
    )
    return [row["stock_class"] for row in cur.fetchall()]


def get_share_count(stock_class: str, year: int) -> float:
    """Return the share count (expressed in thousands) for the given
    ``stock_class`` and ``year``.

    Arguments:
        stock_class: Exact text label of the stock class, e.g.
                     "class b-3 common stock".
        year       : Four-digit calendar year (e.g. ``2009``).

    Returns:
        The numeric share count as a floating-point number.  If the requested
        combination does not exist, ``ValueError`` is raised.
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT shares_thousands
        FROM capital_stock
        WHERE stock_class = ? AND year = ?
        LIMIT 1;
        """,
        (stock_class, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No share-count entry for stock_class='{stock_class}', year={year}."
        )
    return float(row["shares_thousands"])
