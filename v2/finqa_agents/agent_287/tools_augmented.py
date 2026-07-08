"""tools_augmented.py
A richer suite of domain-specific helper functions that sit on top of the
augmented synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The public surface intentionally exposes generic building blocks instead of
single-purpose helpers so that obtaining the final answer requires the agent to
compose several tools in multiple steps.
"""

from typing import List, Dict
import sqlite3
import os

# ----------------------------------------------------------------------------
# Configuration – the DB location can be overridden via env var so that the
# evaluation harness can point every process to the correct file.
# ----------------------------------------------------------------------------
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

# ----------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ----------------------------------------------------------------------------

def _get_connection():
    """Return a *new* sqlite3 connection. Callers must close it."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(cursor, query: str, params: tuple):
    cursor.execute(query, params)
    row = cursor.fetchone()
    if row is None:
        raise ValueError("Query returned no rows – parameters were %s" % (params,))
    return row[0]


def _signed_amount(acquisition_name: str, category_name: str) -> float:
    """Return the *signed* amount (in USD thousands) for one category at a given
    acquisition.

    In the augmented schema the `asset_line_items.amount` column is stored as an
    absolute value.  The sign is carried by the `balance_type` column of
    `asset_categories` ("asset" = +, "liability" = −).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT sum(li.amount), c.balance_type
        FROM acquisitions   a
        JOIN asset_line_items li ON li.acquisition_id = a.id
        JOIN asset_categories c  ON c.id = li.category_id
        WHERE lower(a.target_name)  = lower(?)
          AND lower(c.name)         = lower(?)
        GROUP BY c.balance_type
        """,
        (acquisition_name, category_name),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No line-item found for acquisition '{acquisition_name}' and category '{category_name}'."
        )
    amount_abs, balance_type = row
    signed = float(amount_abs)
    if balance_type.lower().startswith("liability"):
        signed *= -1
    return signed

# ----------------------------------------------------------------------------
# Public tools (exposed to the agent)
# ----------------------------------------------------------------------------

def list_acquisitions() -> List[str]:
    """Return the names of all acquisitions contained in the database."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT target_name FROM acquisitions ORDER BY target_name")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def list_category_names() -> List[str]:
    """Return all recognised asset / liability category names.
    Mostly a distractor but can help an agent discover permissible values.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM asset_categories ORDER BY name")
    cats = [r[0] for r in cur.fetchall()]
    conn.close()
    return cats


def get_amount_for_category(acquisition_name: str, category_name: str) -> float:
    """Return the *signed* amount (in thousands USD) for `category_name` at the
    specified `acquisition_name`.
    """
    return _signed_amount(acquisition_name, category_name)


def get_balance_type(category_name: str) -> str:
    """Return "asset" or "liability" for the given category.
    This is more of a distractor – not needed to solve the core task – but can
    be used by more sophisticated reasoning chains.
    """
    conn = _get_connection()
    cur = conn.cursor()
    balance_type = _fetch_one(
        cur,
        "SELECT balance_type FROM asset_categories WHERE lower(name)=lower(?)",
        (category_name,),
    )
    conn.close()
    return balance_type


def get_total_consideration(acquisition_name: str) -> float:
    """Return the total purchase consideration (USD thousands) for the acquisition."""
    conn = _get_connection()
    cur = conn.cursor()
    consideration = _fetch_one(
        cur,
        "SELECT total_consideration FROM acquisitions WHERE lower(target_name)=lower(?)",
        (acquisition_name,),
    )
    conn.close()
    return float(consideration)


def get_industry(acquisition_name: str) -> str:
    """Return the industry for the given acquisition (pure distraction)."""
    conn = _get_connection()
    cur = conn.cursor()
    industry = _fetch_one(
        cur,
        "SELECT industry FROM acquisitions WHERE lower(target_name)=lower(?)",
        (acquisition_name,),
    )
    conn.close()
    return industry


# What we export when someone does `from tools_augmented import *`
__all__ = [
    "list_acquisitions",
    "list_category_names",
    "get_amount_for_category",
    "get_balance_type",
    "get_total_consideration",
    "get_industry",
]
