"""tools_augmented.py

Augmented tool-kit that works with the richer schema produced by
`synthetic_db_generator_augmented.py`.  The objective is to expose a set of
fine-grained helper functions that *indirectly* lead to the final answer while
also adding plentiful side-paths that an incautious reasoning agent could waste
cycles on.

Design goals
============
1. Force the agent to perform at least a three-hop chain:
      property_name  ->  property_id  ->  (valuation & interest%)  ->  maths
2. Provide additional, tempting but ultimately irrelevant tools so that the
   action space looks noisier.
3. Keep every tool single-purpose – no SQL leaks, no combined logic.  This
   emulates the kind of atomic tools a real-world tool-calling LLM might have.

Key database tables referenced
------------------------------
* properties(id, name, city, address)
* valuations(id, property_id, valuation_type, amount_million, valuation_date)
* acquisitions(id, property_id, interest_percent, transaction_date, description)
* mortgages(id, property_id, outstanding_amount_million, interest_rate, maturity_date)
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Union

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported as tools)
# ---------------------------------------------------------------------------
_DB_FILENAME = os.getenv("FINANCE_DB", "synthetic_finance.db")


def _query_all(query: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only query and return *all* rows as tuples."""
    with sqlite3.connect(_DB_FILENAME) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows


def _query_single_value(query: str, params: tuple = ()) -> Union[str, float, int]:
    """Execute *query* expecting exactly one row and one column.
    Raises ValueError if the expectation is not met."""
    rows = _query_all(query, params)
    if len(rows) != 1 or rows[0][0] is None:
        raise ValueError(f"Expected exactly one result but got {len(rows)} for params {params}")
    return rows[0][0]


# ---------------------------------------------------------------------------
# Exported tools
# ---------------------------------------------------------------------------
__all__ = [
    # navigation helpers
    "find_property_ids_by_name",
    "get_property_name",
    # core financial look-ups
    "get_latest_interest_percent",
    "get_valuation_by_type",
    # maths utilities
    "convert_percent_to_fraction",
    "convert_millions_to_dollars",
    "multiply_values",
    # distractor / optional helpers
    "list_properties_in_city",
    "get_tax_assessed_value",
    "get_outstanding_mortgage_balance",
]

# ---------------------------------------------------------------------------
# Navigation helpers
# ---------------------------------------------------------------------------

def find_property_ids_by_name(name_substring: str) -> List[int]:
    """Return *all* property IDs whose name contains *name_substring* (case-insensitive).

    Example:
        >>> find_property_ids_by_name("fifth avenue")
        [3]
    """
    query = """
        SELECT id FROM properties WHERE LOWER(name) LIKE LOWER(?)
    """
    pattern = f"%{name_substring}%"
    rows = _query_all(query, (pattern,))
    return [row[0] for row in rows]


def get_property_name(property_id: int) -> str:
    """Return the canonical name for *property_id*."""
    query = "SELECT name FROM properties WHERE id = ?"
    return _query_single_value(query, (property_id,))


# ---------------------------------------------------------------------------
# Financial look-ups
# ---------------------------------------------------------------------------

def get_latest_interest_percent(property_id: int) -> float:
    """Return the *most recent* interest_percent for *property_id* based on the
    max(transaction_date).  The function assumes ISO date strings in the DB.
    """
    query = """
        SELECT interest_percent
        FROM acquisitions
        WHERE property_id = ?
        ORDER BY transaction_date DESC
        LIMIT 1
    """
    return float(_query_single_value(query, (property_id,)))


def get_valuation_by_type(property_id: int, valuation_type: str) -> float:
    """Return the valuation amount (in millions USD) for the first row matching
    *property_id* and *valuation_type* ordered by valuation_date DESC.
    """
    query = """
        SELECT amount_million
        FROM valuations
        WHERE property_id = ? AND LOWER(valuation_type) = LOWER(?)
        ORDER BY valuation_date DESC
        LIMIT 1
    """
    return float(_query_single_value(query, (property_id, valuation_type)))


# ---------------------------------------------------------------------------
# Generic maths helpers
# ---------------------------------------------------------------------------

def convert_percent_to_fraction(percent: float) -> float:
    """Convert percentage (e.g. 49.9) -> decimal (0.499)."""
    return percent / 100.0


def convert_millions_to_dollars(millions: float) -> float:
    """Convert x millions USD to plain dollars."""
    return millions * 1_000_000.0


def multiply_values(a: float, b: float) -> float:
    """Return a * b."""
    return a * b


# ---------------------------------------------------------------------------
# Distractor helpers (noise)
# ---------------------------------------------------------------------------

def list_properties_in_city(city: str) -> List[str]:
    """Return *names* (not IDs) of properties located in *city*.
    Intended mainly as a distraction; not required for solving the question."""
    query = "SELECT name FROM properties WHERE LOWER(city) = LOWER(?) ORDER BY name"
    rows = _query_all(query, (city,))
    return [row[0] for row in rows]


def get_tax_assessed_value(property_id: int) -> float:
    """Return the most recent *tax_assessed* valuation for the property, if it
    exists.  (Distractor – different valuation_type than what is needed.)"""
    return get_valuation_by_type(property_id, "tax_assessed")


def get_outstanding_mortgage_balance(property_id: int) -> float:
    """Return the outstanding mortgage balance (in millions) – pure distraction."""
    query = """
        SELECT outstanding_amount_million
        FROM mortgages
        WHERE property_id = ?
        ORDER BY maturity_date DESC
        LIMIT 1
    """
    return float(_query_single_value(query, (property_id,)))
