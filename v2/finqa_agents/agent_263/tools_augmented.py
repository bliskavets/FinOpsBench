#!/usr/bin/env python3
"""
tools_augmented.py

A richer collection of *tool* functions that an LLM-based agent can call while
solving the evaluation task in the augmented environment.  The functions expose
only narrowly-scoped, semantically meaningful operations – **never** raw SQL –
and are intentionally organised so that the agent must perform several hops
(identify the company → fetch opening/closing balances → calculate the
percentage change).

Extra, non-essential tools are also provided so that shortcut-seeking policies
can stray into unhelpful branches, thereby increasing the difficulty of the
benchmark.
"""

from __future__ import annotations

import os
import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

_DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Return a read-only SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _fetch_one_value(query: str, params: Tuple) -> int:
    """Utility wrapper returning the first column of the first row or raises."""
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no result for parameters %s" % (params,))
        return row[0]


# ---------------------------------------------------------------------------
# Exposed tool functions
# ---------------------------------------------------------------------------


def list_companies() -> List[str]:
    """Return the list of all company names in the database."""
    query = "SELECT name FROM companies ORDER BY name"
    with _get_connection() as conn:
        cur = conn.execute(query)
        return [r[0] for r in cur.fetchall()]


def get_company_id(company_name: str) -> int:
    """Return the internal numeric identifier for *company_name*.

    An agent typically needs this ID before it can query other tables.
    """
    query = "SELECT id FROM companies WHERE name = ? LIMIT 1"
    return _fetch_one_value(query, (company_name,))


def get_goodwill_balance(company_name: str, *, snapshot_date: str) -> int:
    """Return goodwill *gross carrying amount* (in thousands) on a concrete date."""
    company_id = get_company_id(company_name)
    query = (
        "SELECT amount_thousands FROM goodwill_balance_snapshot "
        "WHERE company_id = ? AND snapshot_date = ? LIMIT 1"
    )
    return _fetch_one_value(query, (company_id, snapshot_date))


def get_goodwill_opening_balance(company_name: str, year: int) -> int:  # noqa: D401
    """Return goodwill opening balance (first snapshot) for *year*.

    Opening is defined by snapshot_type = 'opening'.
    """
    company_id = get_company_id(company_name)
    query = (
        "SELECT amount_thousands FROM goodwill_balance_snapshot "
        "WHERE company_id = ? AND snapshot_type = 'opening' AND substr(snapshot_date,1,4) = ? "
        "LIMIT 1"
    )
    return _fetch_one_value(query, (company_id, str(year)))


def get_goodwill_closing_balance(company_name: str, year: int) -> int:  # noqa: D401
    """Return goodwill closing balance (last snapshot) for *year*.

    Closing is defined by snapshot_type = 'closing'.
    """
    company_id = get_company_id(company_name)
    query = (
        "SELECT amount_thousands FROM goodwill_balance_snapshot "
        "WHERE company_id = ? AND snapshot_type = 'closing' AND substr(snapshot_date,1,4) = ? "
        "LIMIT 1"
    )
    return _fetch_one_value(query, (company_id, str(year)))


# --- Utility maths tool ----------------------------------------------------


def compute_percentage_change(start_amount: int, end_amount: int, *, decimals: int = 1) -> str:  # noqa: E501
    """Calculate percentage change from *start_amount* to *end_amount*.

    Returns a string such as "3.4%" rounded half-up to *decimals* places.
    """
    if start_amount == 0:
        raise ZeroDivisionError("start_amount cannot be zero when computing percentage change")

    pct = (Decimal(end_amount) - Decimal(start_amount)) / Decimal(start_amount) * 100
    quantize_str = "0." + "0" * (decimals - 1) + "1" if decimals > 0 else "1"
    pct_rounded = pct.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)
    return f"{pct_rounded}%"


# --- Distractor / supplementary tools -------------------------------------


def list_goodwill_movements(company_name: str, *, start_date: str, end_date: str) -> List[Dict]:
    """Return granular goodwill movement entries for *company_name* between two dates.

    This tool is **not** required for the correct answer but can mislead
    overly curious agents into chasing irrelevant details.
    """
    company_id = get_company_id(company_name)
    query = (
        "SELECT movement_date, amount_thousands, reason "
        "FROM goodwill_movement "
        "WHERE company_id = ? AND movement_date >= ? AND movement_date <= ? "
        "ORDER BY movement_date"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (company_id, start_date, end_date))
        return [
            {"movement_date": r[0], "amount_thousands": r[1], "reason": r[2]}
            for r in cur.fetchall()
        ]


# ---------------------------------------------------------------------------
# Explicit export list for external discovery
# ---------------------------------------------------------------------------

__all__ = (
    "list_companies",
    "get_company_id",
    "get_goodwill_balance",
    "get_goodwill_opening_balance",
    "get_goodwill_closing_balance",
    "compute_percentage_change",
    "list_goodwill_movements",  # distractor
)
