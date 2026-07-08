"""Tools for interacting with the synthetic finance database (base version).

Only the minimum useful abstractions necessary to compute the answer to the
question are included at this stage.  There is **no** generic SQL access – all
interactions are wrapped in strictly-scoped helper functions so that an agent
has to compose several tool calls (multi-hop reasoning).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).with_suffix(".db")  # defaults to synthetic_finance.db

# Allow overriding the location via an environment variable if needed during
# testing, but fall back to the standard file sitting next to this package.
import os
if "SYNTHETIC_FINANCE_DB" in os.environ:
    _DB_PATH = Path(os.environ["SYNTHETIC_FINANCE_DB"])


def _open_conn():
    """Open a read-only connection to the SQLite DB."""
    # SQLite URI for read-only mode.  If the DB does not exist an exception is
    # raised (which is desirable during debugging).
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Exposed Tool APIs (usable by the agent)
# ---------------------------------------------------------------------------

def get_amount_for_line_item(item_name: str) -> Union[int, float, None]:
    """Return the dollar amount (in millions) for a given purchase-price line.

    Parameters
    ----------
    item_name : str
        The *exact* identifier of the line item in the purchase price
        allocation table (e.g. "goodwill", "net_assets_acquired").  Matching is
        case-insensitive for agent convenience.

    Returns
    -------
    float | int | None
        The numeric amount stored in the database.  If the item cannot be
        found, ``None`` is returned.
    """
    query = "SELECT amount FROM purchase_price_allocation WHERE LOWER(item) = LOWER(?)"
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, (item_name,))
        row = cur.fetchone()
    return row[0] if row else None


def compute_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 0) -> str:
    """Compute *part / whole* as a percent string.

    The function is intentionally separate from the data-access routines so
    that an agent has to orchestrate at least **two hops** (retrieve numbers
    then perform computation) to reach the correct answer.

    Parameters
    ----------
    part, whole : numeric
        Numerator and denominator of the fraction to be expressed as a
        percentage.
    decimals : int, default 0
        Number of decimal places to keep before rounding.

    Returns
    -------
    str
        A human-friendly percentage such as "71%" or "71.2%" depending on the
        requested precision.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator 0")
    pct = (part / whole) * 100
    fmt = f"{{:.{decimals}f}}%" if decimals > 0 else "{:.0f}%"
    return fmt.format(round(pct, decimals))
