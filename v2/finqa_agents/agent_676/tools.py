"""tools.py

A minimal set of *high–level* helper functions ("tools") that an agent can call
in order to obtain the figures required to answer the question.  All direct SQL
access is encapsulated – the agent only sees well-named python functions with
doc-strings that explain their purpose.

Each function opens a *read-only* connection to the SQLite database created by
`synthetic_db_generator.py` (default path: ``synthetic_finance.db``) and returns
plain Python primitives (float, list, …) so that subsequent reasoning can be
performed in regular Python.​
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers – *not* meant to be used by the agent directly
# ---------------------------------------------------------------------------

_DEFAULT_DB_PATH = "synthetic_finance.db"


def _get_db_path() -> str:
    """Return the path to the database.  An env-var can override the default."""
    return os.getenv("SYNTHETIC_FINANCE_DB", _DEFAULT_DB_PATH)


class _DB:
    """Context manager for a read-only SQLite connection."""

    def __enter__(self) -> sqlite3.Connection:  # noqa: D401
        con = sqlite3.connect(_get_db_path())
        con.row_factory = sqlite3.Row
        return con

    def __exit__(self, exc_type, exc_val, exc_tb):  # noqa: D401
        return False  # propagate exceptions if any


# ---------------------------------------------------------------------------
# Public *tool* functions
# ---------------------------------------------------------------------------

def get_capital_expenditure_categories_2017() -> List[str]:
    """Return a list with the *names* of all property & equipment categories.

    The agent can call this first to discover what categories exist before
    requesting the amount for a particular one.
    """
    query = "SELECT category FROM property_equipment_2017 ORDER BY category;"
    with _DB() as con:
        return [row["category"] for row in con.execute(query)]


def get_capital_expenditure_amount_2017(category: str) -> Optional[float]:
    """Return the dollar amount (float) booked in 2017 for a given *category*.

    If the category does not exist, ``None`` is returned.
    """
    query = """
        SELECT amount
        FROM   property_equipment_2017
        WHERE  lower(category) = lower(?)
    """
    with _DB() as con:
        row = con.execute(query, (category,)).fetchone()
        if row is None:
            return None
        return float(row["amount"])


def get_net_capital_expenditure_2017() -> float:
    """Return the *net* property & equipment received during 2017 (float).

    This corresponds to the disclosure line *"property and equipment received
    net of proceeds during 2017"* and is required as the denominator when
    computing the requested percentage.
    """
    category_name = "property and equipment received net of proceeds during 2017"
    amount = get_capital_expenditure_amount_2017(category_name)
    if amount is None:
        raise RuntimeError("Net capital expenditure figure not found in DB.")
    return amount


def get_trucks_and_equipment_amount_2017() -> float:
    """Return the 2017 amount (float) for *Trucks and Equipment* specifically.

    This helper is merely a convenience wrapper around
    ``get_capital_expenditure_amount_2017`` for the most frequently used
    category in this scenario.
    """
    amount = get_capital_expenditure_amount_2017("trucks and equipment")
    if amount is None:
        raise RuntimeError("'trucks and equipment' category not found in DB.")
    return amount


# ---------------------------------------------------------------------------
# A small *utility* tool that can be useful for arithmetic
# ---------------------------------------------------------------------------

def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Return *numerator / denominator* expressed as a percentage.

    The result is rounded to ``decimals`` decimal places (default: 1).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    return round(numerator / denominator * 100, decimals)


# Expose only the public tool functions in __all__ so that an import * picks
# up exactly these names.
__all__ = [
    "get_capital_expenditure_categories_2017",
    "get_capital_expenditure_amount_2017",
    "get_net_capital_expenditure_2017",
    "get_trucks_and_equipment_amount_2017",
    "compute_percentage",
]
