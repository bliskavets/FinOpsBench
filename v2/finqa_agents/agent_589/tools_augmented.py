"""tools_augmented.py

Augmented tool-kit that sits on top of the *augmented* version of the
synthetic database.  The schema was expanded compared to the minimal
environment: amounts are now stored in a separate `rollforward` table that
references a `categories` look-up table via a **category_id** foreign key.

Design goals for this file
--------------------------
1. Keep the surface area fairly small so that an agent must compose several
   calls to arrive at the answer (i.e. no single function gives away the
   solution on its own).
2. Provide a couple of “nice” helper wrappers that *could* be abused by a
   clever agent, but make sure at least one essential data point (the
   settlements adjustment) requires a two-step fetch
   (`get_category_id()` ➜ `get_rollforward_amount_by_id()`).
3. Add a few auxiliary tools that look useful yet are irrelevant to the target
   question (potential distractions).
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Dict, Any, Optional

_DB_PATH = os.path.join(os.getcwd(), "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal low-level helpers (not exported)
# ---------------------------------------------------------------------------

def _ensure_db_exists():
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            "synthetic_finance.db not found. Run the DB generator script first."
        )


def _fetch_one(query: str, params: tuple) -> Optional[Any]:
    _ensure_db_exists()
    with sqlite3.connect(_DB_PATH) as conn:
        row = conn.execute(query, params).fetchone()
    return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    _ensure_db_exists()
    with sqlite3.connect(_DB_PATH) as conn:
        rows = conn.execute(query, params).fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools (exported).  Functions whose names *do not* begin with an
# underscore are automatically considered tools by the agent scaffolding.
# ---------------------------------------------------------------------------

def get_category_id(category_name: str) -> int:
    """Return the integer *id* for a roll-forward category (e.g. "settlements")."""
    cid = _fetch_one(
        "SELECT id FROM categories WHERE name = ?;",
        (category_name,),
    )
    if cid is None:
        raise ValueError(f"Category '{category_name}' not found in DB.")
    return int(cid)


def list_all_categories() -> List[Dict[str, Any]]:
    """Return a list with every category available in the `categories` table."""
    rows = _fetch_all("SELECT id, name, description FROM categories ORDER BY id;")
    return [
        {"id": r[0], "name": r[1], "description": r[2]} for r in rows
    ]


def get_rollforward_amount_by_id(year: int, category_id: int) -> float:
    """Fetch the amount (in millions) for a *specific* year & category id."""
    amt = _fetch_one(
        """
        SELECT amount
          FROM rollforward
         WHERE year = ? AND category_id = ?
        LIMIT 1;
        """,
        (year, category_id),
    )
    if amt is None:
        raise ValueError(
            f"No roll-forward value found for year={year}, category_id={category_id}."
        )
    return float(amt)


def get_ending_unrecognized_tax_benefit(year: int) -> float:
    """
    Convenience wrapper that returns the ending balance (balance at Dec-31) for
    the requested year.  Behind the scenes it resolves the appropriate
    `category_id` first, then fetches the amount.
    """
    bal_cat_id = get_category_id("balance_at_dec_31")
    return get_rollforward_amount_by_id(year, bal_cat_id)

# ---------------------------------------------------------------------------
# Distraction / supplementary utilities (not required for the correct plan)
# ---------------------------------------------------------------------------

def get_average_fx_rate(currency: str, year: int) -> float:
    """Return the *average* USD exchange rate for a given currency and year."""
    rate = _fetch_one(
        "SELECT avg_rate_usd FROM misc_exchange_rates WHERE currency = ? AND year = ?;",
        (currency.upper(), year),
    )
    if rate is None:
        raise ValueError(f"No FX data for {currency} {year}.")
    return float(rate)


def get_tax_audit_status(jurisdiction: str, tax_year: int) -> str:
    """Return the audit status (open/closed/etc.) for a jurisdiction & tax year."""
    status = _fetch_one(
        "SELECT status FROM audit_status WHERE jurisdiction = ? AND tax_year = ?;",
        (jurisdiction, tax_year),
    )
    if status is None:
        raise ValueError(
            f"Audit status unavailable for jurisdiction={jurisdiction}, tax_year={tax_year}."
        )
    return str(status)

# Registry of exported symbols
__all__ = [
    "get_category_id",
    "list_all_categories",
    "get_rollforward_amount_by_id",
    "get_ending_unrecognized_tax_benefit",
    # Distraction helpers below
    "get_average_fx_rate",
    "get_tax_audit_status",
]
