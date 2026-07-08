"""tools_augmented.py
--------------------------------------------------------------------
High-level helpers that sit **on top** of the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

The helper set is intentionally richer (and a little noisier) than the
minimal one used earlier.  The correct solution path now requires at
least **five** hops:

    1. Get the *id* for the transaction-type "balance_begin".
    2. Get the *id* for the transaction-type "cancelled".
    3. Retrieve the units associated with (2013, balance_begin-id).
    4. Retrieve the units associated with (2013, cancelled-id).
    5. Turn the two raw figures into a formatted percentage.

Several additional, but ultimately irrelevant, tools are exported to
increase the search space and make the environment more challenging for
LLM agents.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Union

###############################################################################
# Internal helpers                                                            #
###############################################################################

_DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _connect(db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> sqlite3.Connection:  # noqa: D401
    """Return a *context-managed* connection to the SQLite DB with FK on."""
    db_path = Path(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _fetch_single_value(query: str, params: tuple, db_path: Union[str, Path] = _DEFAULT_DB_PATH):
    """Utility: execute the query and return a single scalar value."""
    with _connect(db_path) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("No data found for provided parameters")
        return row[0]

###############################################################################
# Core task-oriented tools                                                    #
###############################################################################


def list_available_transaction_types(db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> List[str]:
    """Return a list of human-readable names for all transaction types."""
    query = "SELECT name FROM transaction_types ORDER BY name;"
    with _connect(db_path) as conn:
        cur = conn.execute(query)
        return [row[0] for row in cur.fetchall()]


def get_transaction_type_id(name: str, db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> int:
    """Return the primary-key ID that corresponds to *name* in transaction_types."""
    query = "SELECT id FROM transaction_types WHERE name = ?;"
    return int(_fetch_single_value(query, (name,), db_path))


def get_year_id(year: int, db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> int:
    """Return the primary-key ID in *years* for a given calendar year."""
    query = "SELECT id FROM years WHERE year = ?;"
    return int(_fetch_single_value(query, (year,), db_path))


def get_transaction_units_by_id(year: int, transaction_type_id: int, db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> int:
    """Fetch the *units* figure for the (year, transaction_type_id) pair.

    Parameters
    ----------
    year : int
        Calendar year, e.g. 2013.
    transaction_type_id : int
        Foreign-key ID from the transaction_types table.
    """
    query = (
        "SELECT st.units "
        "FROM stock_transactions AS st "
        "JOIN years              AS y  ON y.id  = st.year_id "
        "WHERE y.year = ? AND st.transaction_type_id = ?;"
    )
    return int(_fetch_single_value(query, (year, transaction_type_id), db_path))


def calculate_percentage(part: int, whole: int, precision: int = 2) -> str:
    """Return *part / whole* expressed as a percentage string with given precision."""
    if whole == 0:
        raise ValueError("Cannot divide by zero when calculating percentage")
    pct = (part / whole) * 100
    fmt = "{:." + str(precision) + "f}%"
    return fmt.format(pct)

###############################################################################
# Distractor / helper tools (not needed for the correct answer)               #
###############################################################################


def get_total_compensation_expense(year: int, db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> int:
    """Return the synthetic *comp_expense* units for a given year (noise)."""
    tx_id = get_transaction_type_id("comp_expense", db_path)
    return get_transaction_units_by_id(year, tx_id, db_path)


def get_fair_value_of_grants(year: int, db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> int:
    """Return the synthetic *fair_value* figure for a given year (noise)."""
    tx_id = get_transaction_type_id("fair_value", db_path)
    return get_transaction_units_by_id(year, tx_id, db_path)

###############################################################################
# Public exports                                                              #
###############################################################################

__all__ = [
    # Core path
    "list_available_transaction_types",
    "get_transaction_type_id",
    "get_year_id",
    "get_transaction_units_by_id",
    "calculate_percentage",
    # Noise helpers
    "get_total_compensation_expense",
    "get_fair_value_of_grants",
]