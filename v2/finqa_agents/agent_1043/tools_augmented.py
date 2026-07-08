"""
 tools_augmented.py – Extended toolset for the *augmented* synthetic environment.
 -----------------------------------------------------------------------------
 The database created by `synthetic_db_generator_augmented.py` models multiple
 companies, statement records, accounts, and balances.  To keep the agent away
 from raw SQL access we expose a layered set of abstractions that – when
 composed – lead to the answer, yet are verbose enough to require multiple
 hops.

 Key design choices for added complexity:
   • The agent must resolve IDs from human-readable names before it can query
     balances.
   • Generic helper utilities (e.g., arithmetic) stay the same to encourage
     tool chaining.
   • Additional convenience / distractor tools are included; they are NOT
     needed for the optimal plan but may look tempting.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

###############################################################################
# Internal helpers (NOT exported)                                             #
###############################################################################

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Return a SQLite connection to the augmented synthetic finance DB."""
    return sqlite3.connect(_DB_PATH, check_same_thread=False)

###############################################################################
# ID-RESOLUTION TOOLS                                                          #
###############################################################################

def get_company_id(company_name: str) -> int:
    """Return the unique ID for *company_name* (case-insensitive exact match)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT company_id
              FROM companies
             WHERE LOWER(company_name) = LOWER(?)
            """,
            (company_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in DB")
        return int(row[0])


def get_account_id(account_name: str) -> int:
    """Return the unique ID for *account_name* (case-insensitive exact match)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT account_id
              FROM accounts
             WHERE LOWER(account_name) = LOWER(?)
            """,
            (account_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Account '{account_name}' not found in DB")
        return int(row[0])

###############################################################################
# STATEMENT & BALANCE RETRIEVAL TOOLS                                          #
###############################################################################

def get_statement_id(company_id: int, fiscal_year: int) -> int:
    """Return the statement_id for *company_id* in *fiscal_year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT statement_id
              FROM financial_statements
             WHERE company_id = ? AND fiscal_year = ?
            """,
            (company_id, fiscal_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No financial statement for company_id={company_id}, year={fiscal_year}"
            )
        return int(row[0])


def get_account_balance_by_statement(statement_id: int, account_id: int) -> float:
    """Return the *amount_thousands* recorded for *account_id* on *statement_id*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_thousands
              FROM account_balances
             WHERE statement_id = ? AND account_id = ?
            """,
            (statement_id, account_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No balance exists for statement_id={statement_id} & account_id={account_id}"
            )
        return float(row[0])

###############################################################################
# GENERIC NUMERIC HELPERS                                                      #
###############################################################################

def compute_absolute_change(old_value: float, new_value: float) -> float:
    """Compute *new_value – old_value* (positive means increase)."""
    return new_value - old_value


def convert_change_to_percentage(original_value: float, change: float) -> float:
    """Convert *change* into the percent of *original_value* (e.g., 16.3)."""
    if original_value == 0:
        raise ZeroDivisionError("Original value must be non-zero")
    return (change / original_value) * 100

###############################################################################
# CONVENIENCE & DISTRACTOR TOOLS (not required for the optimal path)          #
###############################################################################

def list_accounts_for_company(company_name: str) -> List[str]:
    """Return distinct account names mentioned in any statement for *company_name*."""
    comp_id = get_company_id(company_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT acc.account_name
              FROM accounts acc
              JOIN account_balances ab  ON acc.account_id = ab.account_id
              JOIN financial_statements fs ON fs.statement_id = ab.statement_id
             WHERE fs.company_id = ?
            """,
            (comp_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_average_goodwill(company_name: str) -> float:
    """Return the average goodwill (across all years) for *company_name*."""
    comp_id = get_company_id(company_name)
    goodwill_id = get_account_id("Goodwill")
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(ab.amount_thousands)
              FROM account_balances ab
              JOIN financial_statements fs ON fs.statement_id = ab.statement_id
             WHERE fs.company_id = ? AND ab.account_id = ?
            """,
            (comp_id, goodwill_id),
        )
        row = cur.fetchone()
        return float(row[0]) if row and row[0] is not None else 0.0

###############################################################################
# Public API signature                                                         #
###############################################################################

__all__: List[str] = [
    # ID resolution
    "get_company_id",
    "get_account_id",
    # Statement / balance retrieval
    "get_statement_id",
    "get_account_balance_by_statement",
    # Core numeric helpers
    "compute_absolute_change",
    "convert_change_to_percentage",
    # Convenience / distractors
    "list_accounts_for_company",
    "get_average_goodwill",
]