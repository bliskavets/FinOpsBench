"""tools_augmented.py – Extended toolset for the augmented synthetic DB (step 6)

These helper functions expose *high-level* read-only accessors that an agent
can chain together to compute the required percentage without ever touching
raw SQL.  All functions operate on the SQLite file produced by
`synthetic_db_generator_augmented.py` (default: ``synthetic_finance.db``).

The answer can be obtained with the following (multi-hop) reasoning path:
   1. Call `get_rate_id("3.95%")` ➜ obtain the internal `rate_id`.
   2. Pass that id to `get_swap_ids_by_rate(rate_id)` ➜ list of candidate swaps.
   3. Filter to *active* USD/current notionals via
      `get_usd_current_notional_for_swaps(swap_ids)` ➜ target notional.
   4. Fetch the universe of *all* active swaps with
      `get_all_active_swap_ids()` and again call
      `get_usd_current_notional_for_swaps(all_swap_ids)` ➜ total notional.
   5. Compute percentage in user code.

Several additional tools are provided that look tempting but do *not* help to
answer the question; they are included to increase the branching factor for an
LLM agent.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Any, Optional

DB_PATH = "synthetic_finance.db"  # default location for augmented DB

# ---------------------------------------------------------------------------
# Internal – obtain read-only connection so agents cannot alter data.
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH):
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Primary tools (useful to solve the task)
# ---------------------------------------------------------------------------

def get_rate_id(rate_percent: str) -> Optional[int]:
    """Return the `id` from *interest_rates* for the exact `rate_percent`.
    Example: get_rate_id("3.95%") ➜ 1 (or whatever id was assigned).
    Returns None if the rate string does not exist.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM interest_rates WHERE rate_percent = ?", (rate_percent,))
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def get_swap_ids_by_rate(rate_id: int) -> List[int]:
    """Retrieve swap ids that reference the given `rate_id` **and** whose
    underlying instrument is categorized as a *swap* (category = 'swap').
    Both *active* and *inactive* swaps are returned – later filtering is
    required.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.id
            FROM swaps s
            JOIN financial_instruments fi ON fi.id = s.instrument_id
            WHERE s.rate_id = ? AND fi.category = 'swap'
            """,
            (rate_id,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_all_active_swap_ids() -> List[int]:
    """Return ids of all swaps whose instrument is *active* and category 'swap'."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.id
            FROM swaps s
            JOIN financial_instruments fi ON fi.id = s.instrument_id
            WHERE fi.category = 'swap' AND fi.status = 'active'
            """
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_usd_current_notional_for_swaps(swap_ids: List[int]) -> int:
    """Sum *USD* / *current* notional amounts for the given swap ids.

    The function ignores rows where `currency != 'USD'` or `is_current = 0`.
    Returns the integer total (0 if none qualify).
    """
    if not swap_ids:
        return 0

    placeholder = ",".join(["?"] * len(swap_ids))
    query = f"""
        SELECT SUM(notional_amount)
        FROM notional_details
        WHERE swap_id IN ({placeholder})
          AND currency = 'USD'
          AND is_current = 1
    """

    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, swap_ids)
        total = cur.fetchone()[0]
        return 0 if total is None else int(total)
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (less helpful for the question)
# ---------------------------------------------------------------------------

def list_all_instrument_categories() -> List[str]:
    """Return a list of distinct categories present in financial_instruments."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT category FROM financial_instruments")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_total_inactive_swap_notional() -> int:
    """Compute total notional (USD/current) for *inactive* swaps only.
    Primarily a red-herring; not needed for the answer.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(nd.notional_amount)
            FROM notional_details nd
            JOIN swaps s ON s.id = nd.swap_id
            JOIN financial_instruments fi ON fi.id = s.instrument_id
            WHERE fi.category = 'swap' AND fi.status = 'inactive'
              AND nd.currency = 'USD' AND nd.is_current = 1
            """
        )
        val = cur.fetchone()[0]
        return 0 if val is None else int(val)
    finally:
        conn.close()


def get_rate_list() -> List[str]:
    """Return all rate_percent values available in the DB."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT rate_percent FROM interest_rates ORDER BY id")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()