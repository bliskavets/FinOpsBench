#!/usr/bin/env python3
"""
tools_augmented.py

A richer collection of helper-tools built on top of the AUGMENTED
SQLite database produced by *synthetic_db_generator_augmented.py*.

They expose the relevant information through several small abstractions so
that an agent has to combine them (multi-hop reasoning) in order to answer
questions such as
    "what are the total current liabilities for 2013?"

Schema reminder
---------------
accounts(account_id, account_name, account_type, is_current)
yearly_amounts(record_id, account_id, fiscal_year, amount)
notes(note_id, fiscal_year, note_text)

Important design goals
----------------------
1.  No direct SQL access for an agent – only the functions defined here.
2.  Provide **more** functionality than required, so that sub-optimal action
    sequences are possible (distractors), thereby increasing task difficulty.
3.  Keep the path to the correct answer feasible in several (≥2) hops.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Tuple, Sequence

# ---------------------------------------------------------------------------
# Locate the database --------------------------------------------------------
# ---------------------------------------------------------------------------
_DB_PATH = Path(os.getenv("FINANCE_DB", "synthetic_finance.db"))

if not _DB_PATH.exists():
    raise FileNotFoundError(
        "Augmented finance DB not found. Did you run synthetic_db_generator_augmented.py?"
    )

# ---------------------------------------------------------------------------
# Internal helpers -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Sequence = ()) -> List[Tuple]:
    """Run the given SELECT and return a list of tuples."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows


def _fetchone(query: str, params: Sequence = ()) -> Tuple | None:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row


# ---------------------------------------------------------------------------
# Public tools ---------------------------------------------------------------
# ---------------------------------------------------------------------------

def get_account_id(account_name: str) -> int:
    """Return the *account_id* that matches the provided name (case-insensitive)."""
    row = _fetchone(
        """
        SELECT account_id
        FROM   accounts
        WHERE  lower(account_name) = lower(?)
        LIMIT  1;
        """,
        (account_name,),
    )
    if row is None:
        raise ValueError(f"Unknown account name: {account_name!r}")
    return int(row[0])


def get_account_amount(account_identifier: int | str, fiscal_year: int) -> float:
    """Return the *amount* (in millions) for the given account and year.

    The account can be referenced either by *id* (int) or by *name* (str).
    """
    if isinstance(account_identifier, str):
        account_id = get_account_id(account_identifier)
    else:
        account_id = account_identifier

    row = _fetchone(
        """
        SELECT amount
        FROM   yearly_amounts
        WHERE  account_id = ? AND fiscal_year = ?
        LIMIT  1;
        """,
        (account_id, fiscal_year),
    )
    if row is None:
        raise ValueError(
            f"No amount stored for account_id={account_id} in year {fiscal_year}."
        )
    return float(row[0])


def list_current_liability_accounts() -> List[Tuple[int, str]]:
    """Return a list of (account_id, account_name) tuples that are *current liabilities*."""
    rows = _fetchall(
        """
        SELECT account_id, account_name
        FROM   accounts
        WHERE  account_type = 'liability' AND is_current = 1
        ORDER  BY account_id;
        """
    )
    return [(int(r[0]), str(r[1])) for r in rows]


def sum_account_amounts(account_ids: List[int], fiscal_year: int) -> float:
    """Return the combined amount for all provided account IDs for a given year."""
    if not account_ids:
        return 0.0
    placeholders = ",".join("?" * len(account_ids))
    query = (
        f"SELECT SUM(amount) FROM yearly_amounts WHERE fiscal_year = ?"
        f" AND account_id IN ({placeholders});"
    )
    row = _fetchone(query, (fiscal_year, *account_ids))
    return float(row[0] or 0.0)


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return *numerator / denominator* formatted as a percent string."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator 0.")
    pct = (numerator / denominator) * 100
    return f"{pct:.{decimals}f}%"

# Additional – potential distractors ---------------------------------------

def list_accounts_by_type(account_type: str) -> List[str]:
    """Return the names of all accounts of the given *type* (asset, liability, …)."""
    rows = _fetchall(
        """
        SELECT account_name
        FROM   accounts
        WHERE  lower(account_type) = lower(?)
        ORDER  BY account_name;
        """,
        (account_type,),
    )
    return [r[0] for r in rows]


def get_notes_for_year(fiscal_year: int) -> List[str]:
    """Return any narrative notes attached to the given fiscal year."""
    rows = _fetchall(
        """
        SELECT note_text FROM notes WHERE fiscal_year = ? ORDER BY note_id;
        """,
        (fiscal_year,),
    )
    return [r[0] for r in rows]


# Convenience alias – long-term debt ---------------------------------------

def get_long_term_debt_amount(fiscal_year: int) -> float:
    """Return the amount (in millions) for the *long-term debt* account."""
    return get_account_amount("long-term debt", fiscal_year)


__all__ = [
    "get_account_id",
    "get_account_amount",
    "list_current_liability_accounts",
    "sum_account_amounts",
    "calculate_percentage",
    # Extras
    "list_accounts_by_type",
    "get_notes_for_year",
    "get_long_term_debt_amount",
]