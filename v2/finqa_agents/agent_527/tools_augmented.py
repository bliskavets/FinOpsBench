"""tools_augmented.py
A richer toolset built on top of the augmented synthetic_finance.db produced by
synthetic_db_generator_augmented.py.

The philosophy behind these helpers is to force an agent to chain several tool
invocations in order to eventually obtain the numerical values needed for the
question.  Only *abstract* accessors are exposed – there is **no** free-form SQL
authorized.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Union

_DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Low-level helpers (internal – NOT exposed as tools) --------------------------
# -----------------------------------------------------------------------------

def _get_conn():
    """Return a fresh SQLite connection to the synthetic DB (read-only mode)."""
    return sqlite3.connect(_DB_PATH)

# -----------------------------------------------------------------------------
# Tool 1 ----------------------------------------------------------------------
# -----------------------------------------------------------------------------

def list_all_banks() -> List[str]:
    """Return the list of all bank names present in the database.

    Useful for exploration or validation.  Example::

        >>> list_all_banks()
        ['State Street Corporation', 'Bank of Springfield', ...]
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM banks ORDER BY name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names

# -----------------------------------------------------------------------------
# Tool 2 ----------------------------------------------------------------------
# -----------------------------------------------------------------------------

def fetch_bank_id(bank_name: str) -> int:
    """Translate a *bank_name* into its internal surrogate key (integer id).

    Raises a ValueError if the bank cannot be found.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM banks WHERE name = ?;", (bank_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unrecognised bank name: {bank_name}")
    return row[0]

# -----------------------------------------------------------------------------
# Tool 3 ----------------------------------------------------------------------
# -----------------------------------------------------------------------------

def list_deposit_types() -> List[str]:
    """Return every deposit type recorded in the DB (exploratory helper)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM deposit_types ORDER BY name;")
    types = [row[0] for row in cur.fetchall()]
    conn.close()
    return types

# -----------------------------------------------------------------------------
# Tool 4 ----------------------------------------------------------------------
# -----------------------------------------------------------------------------

def fetch_deposit_type_id(deposit_type_name: str) -> int:
    """Return the surrogate key for a given *deposit_type_name*.

    Example::
        >>> fetch_deposit_type_id('client deposits')
        1
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM deposit_types WHERE name = ?;", (deposit_type_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown deposit type: {deposit_type_name}")
    return row[0]

# -----------------------------------------------------------------------------
# Tool 5 ----------------------------------------------------------------------
# -----------------------------------------------------------------------------

def fetch_deposit_balance_million(bank_id: int, deposit_type_id: int, year: int) -> int:
    """Return the amount (in whole millions USD) for the provided composite key.

    Parameters
    ----------
    bank_id : int
        Primary-key obtained via `fetch_bank_id()`.
    deposit_type_id : int
        Primary-key obtained via `fetch_deposit_type_id()`.
    year : int
        Calendar year (e.g., 2018).
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_million
        FROM   deposit_balances
        WHERE  bank_id = ? AND deposit_type_id = ? AND year = ?;
        """,
        (bank_id, deposit_type_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No balance found for bank_id={bank_id}, deposit_type_id={deposit_type_id}, year={year}"
        )
    return row[0]

# -----------------------------------------------------------------------------
# Tool 6 ----------------------------------------------------------------------
# -----------------------------------------------------------------------------

def calculate_percentage_change(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Return the percentage change from *old_value* → *new_value* rounded to one decimal."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a zero base value.")
    change = (new_value - old_value) / old_value * 100
    return round(change, 1)

# -----------------------------------------------------------------------------
# Distraction / exploratory tools (optional) ----------------------------------
# -----------------------------------------------------------------------------

def random_bank_sample(k: int = 2) -> List[str]:
    """Return *k* random bank names. Mostly a distraction for less strategic agents."""
    import random

    names = list_all_banks()
    random.shuffle(names)
    return names[:k]


def average_balance_for_bank(bank_id: int, start_year: int, end_year: int) -> float:
    """Compute the average *total deposits* amount_million for a bank over a period.

    This is *not* needed for the main question but looks tempting.
    """
    dep_type_id = fetch_deposit_type_id("total deposits")
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(amount_million)
        FROM   deposit_balances
        WHERE  bank_id = ? AND deposit_type_id = ? AND year BETWEEN ? AND ?;
        """,
        (bank_id, dep_type_id, start_year, end_year),
    )
    avg_val = cur.fetchone()[0]
    conn.close()
    return avg_val if avg_val is not None else 0.0
