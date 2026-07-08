"""Collection of high-level helper functions ("tools") that an agent can
invoke to reason over the synthetic finance data set.  NO function exposes raw
SQL to the agent – every helper is a small, documented abstraction that
retrieves or derives exactly one piece of information.  Each tool is designed
so that answering the target question requires multiple hops / tool calls.

All monetary figures are expressed in *millions* of USD, following the source
scenario.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Literal

# ---------------------------------------------------------------------------
# Internal utilities – not meant to be used by the agent directly
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")

_VALID_CATEGORIES: set[str] = {"operating", "investing", "financing"}


def _query_single_amount(year: int, category: str) -> float:
    """Low-level helper that fetches exactly one (year, category) amount.

    Raises KeyError if no such record exists.  INTERNAL USE ONLY.
    """
    if category not in _VALID_CATEGORIES:
        raise ValueError(
            f"Unknown cash-flow category '{category}'. Expected one of {_VALID_CATEGORIES}."
        )

    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database not found at '{_DB_PATH.resolve()}'. Make sure the synthetic "
            "database has been generated via synthetic_db_generator.py before using the tools."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT amount_million
              FROM cash_flows
             WHERE year = ? AND category = ?
            """,
            (year, category),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(
                f"No cash-flow entry for year {year} & category '{category}' in the DB."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Public agent-facing tools
# ---------------------------------------------------------------------------

def get_cash_flow_amount(year: int, category: Literal["operating", "investing", "financing"]) -> float:  # noqa: E501
    """Return the *signed* amount (in millions USD) for the specified cash-flow
    `category` and `year`.

    Example usage:
        >>> get_cash_flow_amount(2017, "operating")
        22110.0

    A *positive* value means "cash provided" (inflow) whereas a *negative* value
    means "cash used" (outflow).
    """
    return _query_single_amount(year, category)


def get_absolute_cash_flow_amount(year: int, category: Literal["operating", "investing", "financing"]) -> float:  # noqa: E501
    """Return the *absolute* (always non-negative) amount for a given cash-flow
    `category` and `year`.

    This is a convenience wrapper around `get_cash_flow_amount` that strips the
    algebraic sign, useful when ratios or percentages require a magnitude
    comparison irrespective of in-/out-flow direction.
    """
    return abs(get_cash_flow_amount(year, category))


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return a human-friendly percentage string.

      percentage = numerator / denominator × 100
    The result is rounded to `decimals` decimal places and suffixed with "%".

    Example
    -------
    >>> compute_percentage(2, 8)
    '25.0%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage computation is zero.")

    pct = numerator / denominator * 100.0
    format_spec = f".{'0' if decimals == 0 else decimals}f"
    return format(pct, format_spec) + "%"