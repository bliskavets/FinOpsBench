#!/usr/bin/env python3
"""
Augmented public TOOL SET for the synthetic environment (step 6)
----------------------------------------------------------------
Every function declared in *this* file is meant to be callable by an external
agent (using the smol-agents Tool interface).  The helpers expose only
business-level semantics – *never* raw SQL – so that an agent is forced to
reason about which high-level facts it needs, combine them, and only then
arrive at the final answer.

Compared with the first (non-augmented) version, we purposefully:
  • Split information across different logical categories (debt, capital,
    liquidity, …) and across multiple rows.
  • Offer several "tempting but redundant" tools that return data not strictly
    required to answer the target question – a gentle trap for weaker agents.

The canonical path that our reference plan will follow is:
    1. Call `get_debt_components(fy)` to retrieve the *three* granular debt
       figures for FY-2006.
    2. Use `sum_amounts()` to obtain *total_debt* indirectly.
    3. Extract `current_portion_long_term_debt` from the same dict.
    4. Compute the percentage via `calculate_percentage()`.

Nothing prevents an agent from discovering a shortcut (e.g. directly querying
`get_capital_item(fy, "total_debt")`); still, the existence of multiple paths
makes the environment richer and more realistic.
"""

import os
import sqlite3
from pathlib import Path
from typing import Dict, List, Union

# ---------------------------------------------------------------------------
# Locate the SQLite database produced by *synthetic_db_generator_augmented.py*
# – the path can be overridden by an environment variable so that both the
# development and the evaluation harness agree on the same location.
# ---------------------------------------------------------------------------
_DB_PATH = Path(os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db"))

# ---------------------------------------------------------------------------
# Internal helpers (NOT part of the public tool interface)
# ---------------------------------------------------------------------------


def _query(sql: str, params: tuple) -> List[tuple]:
    """Run *sql* with *params* (read-only) and return all rows as list."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database not found at {_DB_PATH}. Did you generate it?"
        )
    conn = sqlite3.connect(str(_DB_PATH))
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_single_amount(fiscal_year: int, item_name: str) -> float:
    """Return *amount_mn* for the given (year, item_name)."""
    rows = _query(
        """
        SELECT amount_mn
          FROM financial_items
         WHERE fiscal_year = ?
           AND item_name   = ?
        """,
        (fiscal_year, item_name),
    )
    if not rows:
        raise ValueError(f"No entry found for '{item_name}' in FY{fiscal_year}.")
    return float(rows[0][0])


def _fetch_items_by_type(fiscal_year: int, item_type: str) -> Dict[str, float]:
    """Return a mapping *item_name → amount_mn* for the given type/year."""
    rows = _query(
        """
        SELECT item_name, amount_mn
          FROM financial_items
         WHERE fiscal_year = ?
           AND item_type   = ?
        """,
        (fiscal_year, item_type),
    )
    return {name: float(amount) for name, amount in rows}

# ---------------------------------------------------------------------------
# PUBLIC TOOLS
# ---------------------------------------------------------------------------


def get_debt_components(fiscal_year: int) -> Dict[str, float]:
    """Return all *debt* line-items for the specified fiscal year.

    The resulting dictionary typically contains:
        {"notes_payable": …,
         "current_portion_long_term_debt": …,
         "long_term_debt": …}

    Values are expressed in millions of dollars.
    """
    return _fetch_items_by_type(fiscal_year, "debt")


def get_capital_item(fiscal_year: int, item_name: str) -> float:
    """Return a single figure that belongs to the *capital* category.

    Example usages (all FY-2006):
        >>> get_capital_item(2006, "total_debt")
        6049.0
        >>> get_capital_item(2006, "total_capital")
        12957.0

    Although this tool can yield `total_debt` directly (a tempting shortcut),
    our reference solution will *not* make use of it – the agent is free to
    choose whichever path it prefers.
    """
    return _fetch_single_amount(fiscal_year, item_name)


def get_liquidity_items(fiscal_year: int) -> Dict[str, float]:
    """Return cash & near-cash positions (purely distractive for this task).
    Provided solely to enlarge the branching factor for the agent.
    """
    return _fetch_items_by_type(fiscal_year, "liquidity")


def sum_amounts(amounts: Union[List[float], Dict[str, float]]) -> float:
    """Return the arithmetic sum of the provided *amounts* (in millions).

    `amounts` can be either a list/tuple of numeric values or a mapping whose
    values are numeric.  Non-numeric values trigger a `TypeError`.
    """
    if isinstance(amounts, dict):
        values = amounts.values()
    else:
        values = amounts
    total = 0.0
    for v in values:
        total += float(v)
    return total


def calculate_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 1) -> float:
    """Return (part / whole) · 100, rounded to *decimals* decimal places."""
    whole = float(whole)
    if whole == 0:
        raise ZeroDivisionError("Argument 'whole' is zero; cannot compute percentage.")
    pct = float(part) / whole * 100.0
    return round(pct, decimals)
