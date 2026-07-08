"""tools_augmented.py – Higher-level helpers for the *augmented* finance DB
--------------------------------------------------------------------
These helper functions purposefully expose *only* business-level concepts
(company, fiscal period, account, balance) so that a language-model agent
must compose several of them (multi-hop) to finally arrive at the two cash
figures that are needed to answer the question.

Internal SQL details (table names, joins, etc.) are hidden from the agent;
instead compact accessor functions are provided.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

# Path to the SQLite database produced by `synthetic_db_generator_augmented.py`.
DB_PATH = "synthetic_finance.db"

###############################################################################
#                          ─── INTERNAL HELPERS ───                           #
###############################################################################


def _fetch_all(sql: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only query and return *all* rows as a list of tuples."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
    return rows


def _fetch_one(sql: str, params: tuple = ()) -> tuple:
    """Like `_fetch_all` but expects exactly one row and returns that row."""
    rows = _fetch_all(sql, params)
    if not rows:
        raise ValueError("Query returned no rows when exactly one was expected.")
    if len(rows) > 1:
        raise ValueError("Query returned more than one row when only one was expected.")
    return rows[0]

###############################################################################
#                           ─── PUBLIC   TOOLS ───                           #
###############################################################################
#   Note: Every function below is intended to be callable by the agent.       #
###############################################################################

# ---------------------------------------------------------------------------
# Company-level helpers
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the names of all companies available in the dataset."""
    rows = _fetch_all("SELECT name FROM company ORDER BY name")
    return [r[0] for r in rows]


def get_company_id_by_name(exact_name: str) -> int:
    """Return the *internal* company ID for a given *exact* company name."""
    (cid,) = _fetch_one("SELECT id FROM company WHERE name = ?", (exact_name,))
    return cid

# ---------------------------------------------------------------------------
# Fiscal-period helpers
# ---------------------------------------------------------------------------

def list_fiscal_periods(company_id: int, period_type: str = "ANNUAL") -> List[Tuple[int, int]]:
    """List all fiscal periods for a company.

    Return value is a list of (period_id, year) tuples filtered by `period_type`.
    """
    rows = _fetch_all(
        "SELECT id, year FROM fiscal_period WHERE company_id = ? AND period_type = ? ORDER BY year",
        (company_id, period_type.upper()),
    )
    return [(pid, yr) for pid, yr in rows]


def get_fiscal_period_id(company_id: int, year: int, period_type: str = "ANNUAL") -> int:
    """Fetch the unique ID of a company’s fiscal period (e.g. 2004 ANNUAL)."""
    (pid,) = _fetch_one(
        """
        SELECT id FROM fiscal_period
        WHERE company_id = ? AND year = ? AND period_type = ?
        """,
        (company_id, year, period_type.upper()),
    )
    return pid

# ---------------------------------------------------------------------------
# Account helpers
# ---------------------------------------------------------------------------

def list_account_types() -> List[str]:
    """Return all account-type names defined in the DB (e.g. Cash & Cash Equivalents)."""
    rows = _fetch_all("SELECT name FROM account_type ORDER BY name")
    return [r[0] for r in rows]


def get_account_id(company_id: int, account_type_name: str) -> int:
    """Given a company and an account-type name, return the *account* ID.

    Each company has exactly one account per account-type in the synthetic
    dataset. If the pair is missing, an error is raised.
    """
    (acc_id,) = _fetch_one(
        """
        SELECT a.id
        FROM account        AS a
        JOIN account_type   AS t ON a.account_type_id = t.id
        WHERE a.company_id = ? AND t.name = ?
        """,
        (company_id, account_type_name),
    )
    return acc_id

# ---------------------------------------------------------------------------
# Balance helpers
# ---------------------------------------------------------------------------

def get_account_balance(account_id: int, fiscal_period_id: int, balance_type: str) -> float:
    """Return a single *numeric* balance for an (account, fiscal-period, balance_type) tuple."""
    (amount,) = _fetch_one(
        """
        SELECT amount FROM account_balance
        WHERE account_id = ? AND fiscal_period_id = ? AND balance_type = ?
        """,
        (account_id, fiscal_period_id, balance_type.upper()),
    )
    return float(amount)

# Provide a convenience wrapper that hides IDs (slightly higher-level)

def get_account_balance_by_names(
    company_name: str,
    account_type_name: str,
    year: int,
    balance_type: str,
) -> float:
    """Same as `get_account_balance`, yet takes human-readable names instead of numeric IDs."""
    cid = get_company_id_by_name(company_name)
    pid = get_fiscal_period_id(cid, year)
    aid = get_account_id(cid, account_type_name)
    return get_account_balance(aid, pid, balance_type)

# ---------------------------------------------------------------------------
# Numeric utilities (pure Python – no DB access)
# ---------------------------------------------------------------------------

def calculate_absolute_change(start_balance: float, end_balance: float) -> float:
    """Compute *end − start* (negative implies a decrease)."""
    return end_balance - start_balance


def calculate_percentage_change(start_balance: float, end_balance: float) -> float:
    """Return percentage decrease/increase relative to the *start* balance.

    Formula: `(start − end) / start * 100`. A drop is returned as a *positive*
    number (e.g. 12.84 means a 12.84 % decrease).
    """
    if start_balance == 0:
        raise ZeroDivisionError("Start balance must not be zero.")
    return (start_balance - end_balance) / start_balance * 100.0

# ---------------------------------------------------------------------------
# Extra (potentially distracting) helpers – the agent is free to call them.
# ---------------------------------------------------------------------------

def get_random_inventory_level(company_name: str, year: int) -> float:
    """Returns a completely irrelevant inventory figure. Exists only as a distraction."""
    cid = get_company_id_by_name(company_name)
    pid = get_fiscal_period_id(cid, year)
    aid = get_account_id(cid, "Inventory")
    return get_account_balance(aid, pid, "END")


# Keep a tidy namespace for easier introspection via `dir()`
__all__ = [
    # Listing helpers
    "list_companies",
    "list_fiscal_periods",
    "list_account_types",
    # ID lookup helpers
    "get_company_id_by_name",
    "get_fiscal_period_id",
    "get_account_id",
    # Balance retrieval helpers
    "get_account_balance",
    "get_account_balance_by_names",
    # Numeric utilities
    "calculate_absolute_change",
    "calculate_percentage_change",
    # Distractor
    "get_random_inventory_level",
]
