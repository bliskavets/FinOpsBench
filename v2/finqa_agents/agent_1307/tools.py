"""tools.py

A small collection of domain-specific helper tools that abstract away the
underlying finance database.  Each tool is designed to perform only a single,
well–defined piece of work so that a multi-step reasoning chain is required to
arrive at the final answer.

All tools internally connect to the SQLite database `synthetic_finance.db`
(which is produced by `synthetic_db_generator.py`).  They never expose SQL nor
raw database objects – the agent only sees clean Python call signatures.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Union

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported as tools)
# ---------------------------------------------------------------------------
_DB_FILENAME = os.getenv("FINANCE_DB", "synthetic_finance.db")


def _query_single_value(query: str, params: tuple[Union[str, int, float], ...]) -> float:
    """Run a parameterised SQL query that must return exactly one row and one
    column.  The result is converted to a Python `float` for uniformity.
    """
    conn = sqlite3.connect(_DB_FILENAME)
    cur = conn.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("No result returned for query: %s with params %s" % (query, params))
    return float(row[0])


# ---------------------------------------------------------------------------
# Exported tools
# ---------------------------------------------------------------------------
__all__ = [
    "get_property_valuation",
    "get_company_interest_percent",
    "convert_percent_to_fraction",
    "convert_millions_to_dollars",
    "multiply_values",
]


def get_property_valuation(property_name: str) -> float:
    """Return the total valuation (in millions of USD) that the consolidated
    interests in *property_name* were transacted for.

    Example usage:
        >>> get_property_valuation("521 fifth avenue")
        245.7
    """
    query = """
        SELECT valuation_million FROM acquisitions
        WHERE LOWER(property_name) = LOWER(?)
    """
    return _query_single_value(query, (property_name,))


def get_company_interest_percent(property_name: str) -> float:
    """Return the percentage economic interest in *property_name* that the
    company acquired.

    Example usage:
        >>> get_company_interest_percent("521 fifth avenue")
        49.9
    """
    query = """
        SELECT interest_percent FROM acquisitions
        WHERE LOWER(property_name) = LOWER(?)
    """
    return _query_single_value(query, (property_name,))


def convert_percent_to_fraction(percent: float) -> float:
    """Convert a percentage value (e.g. 49.9) to its decimal fraction
    (e.g. 0.499)."""
    return percent / 100.0


def convert_millions_to_dollars(millions: float) -> float:
    """Convert a monetary figure expressed in millions of dollars to plain
    dollars.

    For example, 245.7 -> 245,700,000.0
    """
    return millions * 1_000_000.0


def multiply_values(a: float, b: float) -> float:
    """Return the product of the two numeric inputs.  A deliberately generic tool
    so that an agent must combine multiple simple operations to complete its
    reasoning chain."""
    return a * b