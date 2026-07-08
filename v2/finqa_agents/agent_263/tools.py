#!/usr/bin/env python3
"""
tools.py

A small collection of domain-specific helper functions ("tools") that an agent
can invoke.  These tools provide *indirect* access to the underlying SQLite
synthetic database created by ``synthetic_db_generator.py``.

The interface purposefully splits the journey to the final answer into at least
two hops:

1. Retrieve individual goodwill balances for the requested dates.
2. Feed those raw numbers into a second tool that performs the percentage-
   change calculation.

This design forces an agent to reason about which dates to query first and then
how to combine those results, rather than exposing a single convenience call
that would reveal the answer immediately.
"""

import os
import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

_DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Return a read-only SQLite connection to the synthetic database."""
    # The ``uri=True`` mode lets us open the database in read-only mode, which
    # is a nice safety measure in an evaluation environment.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------


def get_goodwill_balance_on(date_iso: str) -> int:  # noqa: D401
    """Return the goodwill *gross carrying amount* (in thousands USD) for a specific date.

    Parameters
    ----------
    date_iso: str
        The balance-sheet date formatted as an ISO string ``YYYY-MM-DD``.

    Returns
    -------
    int
        Goodwill balance for that date expressed in *thousands of dollars*.
    """
    query = (
        "SELECT amount_thousands FROM goodwill_balances "
        "WHERE balance_date = ? LIMIT 1"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (date_iso,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No goodwill balance recorded for date {date_iso}.",
            )
        return int(row[0])


def compute_percentage_change(start_amount: int, end_amount: int, *, decimals: int = 1) -> str:  # noqa: D401 E501
    """Compute the percentage increase or decrease between two values.

    The function returns the result as a string with *decimals* fraction digits
    followed by a percent sign, e.g. ``"3.4%"``.

    Parameters
    ----------
    start_amount: int
        The initial value.
    end_amount: int
        The final value.
    decimals: int, default 1
        Number of digits to show after the decimal point in the result.

    Returns
    -------
    str
        Percentage change formatted as a human-readable string.
    """
    if start_amount == 0:
        raise ZeroDivisionError("start_amount cannot be zero when computing percentage change")

    change = Decimal(end_amount - start_amount) / Decimal(start_amount) * 100
    quantize_str = "0." + "0" * (decimals - 1) + "1" if decimals > 0 else "1"
    pct_rounded = change.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)
    return f"{pct_rounded}%"


# ---------------------------------------------------------------------------
# Tool registry (helps external harnesses discover available tools)
# ---------------------------------------------------------------------------

__all__: Tuple[str, ...] = (
    "get_goodwill_balance_on",
    "compute_percentage_change",
)