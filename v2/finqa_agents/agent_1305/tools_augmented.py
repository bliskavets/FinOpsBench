"""Augmented tool-kit tailored for the *augmented* synthetic finance
SQLite database created by `synthetic_db_generator_augmented.py`.

The goal of this module is two–fold:
1.  Provide a sufficiently rich collection of helper functions so that an
    LLM agent can, through tool-calling, discover and piece together the
    information required to answer questions about the data set.
2.  Purposefully include "distractor" utilities that surface irrelevant or
    tangential data points, thereby increasing the reasoning depth (and
    risk of error) for naïve agents.

Design principles
─────────────────
•   No direct *single-hop* path to the final answer exists.  The agent must
    compose multiple tools – e.g. resolve a fiscal year ➔ obtain the
    account ID ➔ fetch the desired balance.
•   The public API purposefully exposes *generic* database abstractions
    instead of bespoke hard-coded shortcuts (e.g. there is *no* function
    called `get_2013_cash_balance()`).
•   All database connections are opened read-only to prevent accidental
    mutation.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:  # pragma: no cover – utility
    """Return a *read-only* SQLite connection to the synthetic finance DB."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Core, generally useful tools
# ---------------------------------------------------------------------------

def list_fiscal_years() -> List[int]:
    """Return all fiscal years available in the dataset, sorted ascending."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT fiscal_year FROM years ORDER BY fiscal_year;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def list_account_types() -> List[str]:
    """Return the names of every account_type we track (e.g. cash, loans)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM account_types ORDER BY name;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_account_id(year: int, account_type_name: str) -> int:
    """Resolve the *accounts.id* given a fiscal year and an account-type.

    Parameters
    ----------
    year
        Fiscal year of interest (e.g. 2013).
    account_type_name
        Value found in the *account_types.name* column, such as
        "cash_and_cash_equivalents".

    Returns
    -------
    int
        Primary-key *id* of the row in `accounts` matching the criteria.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT a.id
              FROM accounts a
              JOIN years y   ON y.id = a.year_id
              JOIN account_types t ON t.id = a.account_type_id
             WHERE y.fiscal_year = ?
               AND t.name = ?;
            """,
            (year, account_type_name),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No account found for year {year} and account-type '{account_type_name}'."
        )
    return row[0]


def get_balance_by_account(account_id: int, balance_type: str = "ending") -> float:
    """Return the *amount_bln* for a given account and balance-type.

    The amount is expressed in *billions of USD*.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_bln FROM balances WHERE account_id = ? AND balance_type = ?;",
            (account_id, balance_type),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Balance not found for account_id={account_id}, type='{balance_type}'."
        )
    return float(row[0])


def get_balances_for_year(year: int, balance_type: str = "ending") -> Dict[str, float]:
    """Return a mapping {account_type_name: amount_bln} for *year* & *balance_type*.

    Useful when an agent prefers to fetch *all* balances first and then
    filter locally – at the risk of processing irrelevant figures.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT t.name, b.amount_bln
              FROM balances b
              JOIN accounts a        ON a.id = b.account_id
              JOIN years y           ON y.id = a.year_id
              JOIN account_types t   ON t.id = a.account_type_id
             WHERE y.fiscal_year = ?
               AND b.balance_type = ?;
            """,
            (year, balance_type),
        )
        rows = cur.fetchall()
    return {name: float(amount) for name, amount in rows}


# ---------------------------------------------------------------------------
# Distractor / domain-adjacent tools (NOT required for the correct answer)
# ---------------------------------------------------------------------------

def get_fx_rate(year: int, currency: str = "EUR") -> float:
    """Return the year-average USD/FX rate (noise table)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fx.usd_rate
              FROM fx_rates fx
              JOIN years y ON y.id = fx.year_id
             WHERE y.fiscal_year = ?
               AND fx.currency = ?;
            """,
            (year, currency),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("Requested FX rate not found.")
    return float(row[0])


def get_total_liabilities(year: int) -> float:
    """Return ending balance for *total_liabilities* (pure distraction)."""
    acc_id = get_account_id(year, "total_liabilities")
    return get_balance_by_account(acc_id, balance_type="ending")


# Exported names (explicit so linting tools know we intend to expose them)
__all__: Tuple[str, ...] = (
    "list_fiscal_years",
    "list_account_types",
    "get_account_id",
    "get_balance_by_account",
    "get_balances_for_year",
    "get_fx_rate",
    "get_total_liabilities",
)