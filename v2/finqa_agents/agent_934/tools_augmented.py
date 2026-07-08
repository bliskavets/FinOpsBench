#!/usr/bin/env python3
"""
tools_augmented.py

A richer set of tools that work against the **augmented** SQLite database
produced by ``synthetic_db_generator_augmented.py``.

The design purposefully splits the retrieval of the final two data items into
several hops, introduces small distractions, and offers utility helpers for
unit-conversion and arithmetic so that an agent has to compose a chain of
calls to reach the answer.

Exposed tools (all callable by an LLM-agent):

1.  find_batch_codes_by_type_and_date(award_type_label, iso_date) -> list[str]
      Locate all stock-award batch codes that match the given award type and
      reference date.  This *must* be called first to learn the canonical
      batch_code for subsequent queries.

2.  get_share_awards_thousands(batch_code) -> int
      Given a batch_code, return the number of share awards (in thousands).

3.  get_fair_value_as_of(batch_code, as_of_date) -> float
      Return the weighted-average grant-date fair value (USD per share) that
      was effective *as of* the supplied date.  If no exact match exists the
      function raises, rather than silently picking another record—forcing the
      agent to provide the correct as_of_date.

4.  convert_thousands_to_shares(value_in_thousands) -> int
      Utility: 762  → 762 000.

5.  multiply(shares, price_per_share) -> float
      Pure arithmetic helper so the agent is not required to do maths on its
      own (and to keep the chain tool-centric).

6.  dollars_to_millions(dollar_amount) -> float
      Convert a dollar figure to millions (rounded to one decimal place).

────────────────────────────────────────────────────────────────────────────
NOTE
────────────────────────────────────────────────────────────────────────────
• Tools **never** expose raw SQL or table structure details.
• A handful of benign distraction helpers (not essential to the correct plan)
  are provided at the bottom; an incautious agent might waste calls on them.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Union

DEFAULT_DB_PATH = Path("synthetic_finance.db")

# ───────────────────────────────── Helper (internal) ─────────────────────────────────

def _ensure_db_exists():
    if not DEFAULT_DB_PATH.exists():
        raise FileNotFoundError(
            "SQLite database not found – have you executed the augmented DB generator?"
        )


def _query_all(query: str, params: tuple[Union[str, int], ...]) -> list[tuple]:
    _ensure_db_exists()
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _query_one(query: str, params: tuple[Union[str, int], ...]):
    rows = _query_all(query, params)
    if not rows:
        raise ValueError(f"No data found for parameters: {params}")
    if len(rows) > 1:
        raise ValueError(
            "Expected a single row but got multiple – refine your query parameters."  # noqa: E501
        )
    return rows[0][0]

# ───────────────────────────────────── Tools ────────────────────────────────────────

def find_batch_codes_by_type_and_date(award_type_label: str, iso_date: str) -> List[str]:
    """Return all batch_code(s) that match *both* award_type and reference date."""
    query = (
        """
        SELECT sab.batch_code
        FROM stock_award_batches sab
        JOIN award_types  at  ON sab.award_type_id = at.id
        JOIN award_dates  ad  ON sab.date_id       = ad.id
        WHERE at.label = ? AND ad.iso_date = ?
        """
    )
    rows = _query_all(query, (award_type_label.lower(), iso_date))
    return [r[0] for r in rows]


def get_share_awards_thousands(batch_code: str) -> int:
    """Return the share_awards_thousands integer for the specified batch."""
    query = "SELECT share_awards_thousands FROM stock_award_batches WHERE batch_code = ?"
    return int(_query_one(query, (batch_code,)))


def get_fair_value_as_of(batch_code: str, as_of_date: str) -> float:
    """Return the fair value applicable on the exact *as_of_date* for the batch."""
    query = (
        "SELECT fair_value FROM fair_value_history "
        "WHERE batch_code = ? AND as_of = ?"
    )
    return float(_query_one(query, (batch_code, as_of_date)))


def convert_thousands_to_shares(value_in_thousands: int) -> int:
    """Convert thousands → absolute shares (e.g., 762 → 762 000)."""
    return value_in_thousands * 1_000


def multiply(shares: int, price_per_share: float) -> float:
    """Return *shares × price_per_share* as a float in USD."""
    return shares * price_per_share


def dollars_to_millions(dollar_amount: float) -> float:
    """Convert raw USD to millions, rounded to one decimal place."""
    return round(dollar_amount / 1_000_000, 1)

# ───────────────────────────── Distraction helpers ────────────────────────────────

def list_all_award_types() -> List[str]:
    """Return every distinct award type label in the database (for curiosity)."""
    rows = _query_all("SELECT label FROM award_types ORDER BY label", tuple())
    return [r[0] for r in rows]


def get_latest_fair_value(batch_code: str) -> float:
    """Return the *most recent* fair value we have for a batch (may be irrelevant)."""
    query = (
        "SELECT fair_value FROM fair_value_history "
        "WHERE batch_code = ? ORDER BY as_of DESC LIMIT 1"
    )
    return float(_query_one(query, (batch_code,)))