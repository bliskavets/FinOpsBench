"""tools_augmented.py
=======================
A richer set of abstractions that sit on top of the *augmented* synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

The idea is to force an agent to compose several tool calls before it can
arrive at the final numeric values needed to answer the question.  No tool
alone gives the answer directly; instead, the agent must:

1. Pull the *entire* end-of-year balance dictionary for a given fiscal year.
2. Isolate the balance that corresponds to a specific award type
   ("non-vested performance awards").  A helper is provided to filter a
   dictionary so that the agent has to make an explicit second call.
3. Once both yearly numbers are known, call a third tool to compute the
   percentage change.

Additional helper tools are included to add breadth and potential
rabbit-holes; they are not required by the optimal plan but are fully
functional.
"""
from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import Dict, List

# Path where the augmented DB is expected to live (created beforehand by the
# build system when synthetic_db_generator_augmented.py is executed).
DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exported)                                             #
###############################################################################

@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:  # noqa: D401
    """Return a cached SQLite connection to the finance database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _fetchall_dict(sql: str, params: tuple = ()) -> List[sqlite3.Row]:  # noqa: ANN001
    """Run a query and return all rows as sqlite3.Row objects."""
    cur = _get_connection().cursor()
    cur.execute(sql, params)
    return cur.fetchall()

###############################################################################
# Public tools available to the agent                                         #
###############################################################################

def list_award_types() -> List[str]:  # type: ignore
    """Return the names of all award types that exist in the database."""
    rows = _fetchall_dict("SELECT name FROM award_type ORDER BY name")
    return [r[0] for r in rows]


def list_end_of_year_balances(year: int) -> Dict[str, int]:  # type: ignore
    """Return a mapping of *award_type_name → balance_thousand* for the given year.

    Only balances with timing = "end" are considered.  The function is purposely
    generic – the agent still has to pick the specific award type that is
    relevant.

    Example
    -------
        >>> list_end_of_year_balances(2012)
        {
            "non-vested performance awards": 509,
            "vested awards": 971,
            "stock-settled SARS": 54,
        }
    """
    sql = (
        """
        SELECT at.name AS award_type_name, ab.balance_thousand
        FROM award_balance ab
        JOIN fiscal_year fy   ON fy.id = ab.fiscal_year_id
        JOIN award_type  at   ON at.id = ab.award_type_id
        WHERE fy.year = ? AND ab.timing = 'end'
        """
    )
    rows = _fetchall_dict(sql, (year,))

    return {row["award_type_name"]: int(row["balance_thousand"]) for row in rows}


def filter_balances_by_award_type(balances: Dict[str, int], award_type_name: str) -> int:  # type: ignore
    """Given a balance dictionary (from the previous tool), return the numeric
    balance for *award_type_name*.

    Raises
    ------
    KeyError
        If the requested award type does not exist in the provided dictionary.
    """
    if award_type_name not in balances:
        raise KeyError(f"Award type '{award_type_name}' not found in balance dictionary.")
    return balances[award_type_name]


def compute_percentage_change(initial_value: int, final_value: int) -> str:  # type: ignore
    """Compute the percentage change from *initial_value* to *final_value*.

    The result is formatted with one decimal place followed by a percent sign.
    A decrease is represented by a negative percentage.

    Example
    -------
        >>> compute_percentage_change(509, 381)
        '-25.1%'
    """
    if initial_value == 0:
        raise ZeroDivisionError("Initial value cannot be zero when computing percentage change.")
    pct = (final_value - initial_value) / initial_value * 100.0
    return f"{round(pct, 1)}%"

###############################################################################
# Symbols to expose to the importing modules / agents                         #
###############################################################################

__all__ = [
    "list_award_types",
    "list_end_of_year_balances",
    "filter_balances_by_award_type",
    "compute_percentage_change",
]