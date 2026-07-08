#!/usr/bin/env python3
"""
tools.py

A first (non-augmented) set of helper tools that an autonomous agent can
employ to answer questions about the synthetic financial database that was
built by *synthetic_db_generator.py*.

The current question we care about is:
    "what are the total current liabilities for 2013?"

In typical accounting language, *current liabilities* comprise the portion of
obligations due within one year.  From the scenario we know that the two
relevant balance-sheet lines are
    • short-term borrowings
    • current portion of long-term debt

To arrive at the requested percentage the agent will additionally have to
compare that amount with the company’s long-term debt.

For didactic reasons the information is exposed through several small tools so
that reaching the final answer requires multiple calls (multi-hop reasoning).
"""

import os
import sqlite3
from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# Helper – locate the database ------------------------------------------------
# ---------------------------------------------------------------------------

_DB_PATH = Path(os.getenv("FINANCE_DB", "synthetic_finance.db"))


def _query_single(item_name: str, fiscal_year: int) -> float:
    """Internal helper: fetch the *value* for a given item and year from SQLite."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Financial database not found at {_DB_PATH.resolve()} – "
            "make sure synthetic_db_generator.py has been executed."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT value
            FROM   balance_sheet_items
            WHERE  item_name = ? AND fiscal_year = ?
            LIMIT  1;
            """,
            (item_name.lower(), fiscal_year),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"No entry found for '{item_name}' in fiscal year {fiscal_year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Exposed tools --------------------------------------------------------------
# ---------------------------------------------------------------------------

def fetch_financial_item_value(item_name: str, fiscal_year: int) -> float:
    """
    Return the numeric value (in millions) of a specific balance-sheet item for
    a given fiscal year.

    Example usage:
        value = fetch_financial_item_value("long-term debt", 2013)
    """
    return _query_single(item_name, fiscal_year)


def get_current_liabilities(fiscal_year: int) -> float:
    """
    Compute and return *total current liabilities* (in millions) for the given
    fiscal year.

    The calculation follows the definition used in the scenario:
        current_liabilities = short-term borrowings
                             + current portion of long-term debt
    """
    short_term = _query_single("short-term borrowings", fiscal_year)
    current_lt = _query_single("current portion of long-term debt", fiscal_year)
    return short_term + current_lt


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """
    Return *numerator / denominator* expressed as a percentage string rounded
    to the requested number of decimal places.

    Example:
        pct = calculate_percentage(532.7, 1129.8)
        # -> '47.1%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage.")
    pct = (numerator / denominator) * 100
    fmt = f"{{pct:.{decimals}f}}%"
    return fmt.format(pct=pct)


# Convenience alias – long-term debt is frequently needed -------------------

def get_long_term_debt(fiscal_year: int) -> float:
    """Return the company’s long-term debt (in millions) for the given year."""
    return _query_single("long-term debt", fiscal_year)


# What an agent might import --------------------------------------------------
__all__: List[str] = [
    "fetch_financial_item_value",
    "get_current_liabilities",
    "get_long_term_debt",
    "calculate_percentage",
]  # Everything intended for external use