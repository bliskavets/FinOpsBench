"""tools_augmented.py

Augmented tool-set for the sponsorship commitments synthetic environment
=======================================================================
This module exposes **higher-level helper functions** that sit **on top of**
the augmented database created by `synthetic_db_generator_augmented.py`.

Goals for the design of this tool-set:
1. Force an agent to take *multiple* hops in order to reach the answer.
   ‑  The path now looks like:
        a. year → year_id  (resolve_year_descriptor)
        b. year_id → list[amount]  (get_commitments_for_year)
        c. list[amount] → scalar   (sum_amounts)
        d. all years minimum list  → scalar  (calculate_total_minimum_commitments)
        e. numerator, denominator → percentage (calculate_percentage)
2. Introduce distracting but perfectly valid tools so that the agent must
   figure out *which* ones are actually relevant.

IMPORTANT: All monetary amounts are stored in **thousands of U.S. dollars** –
exactly as they appear in the underlying scenario.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers – never exposed to the agent directly
# ---------------------------------------------------------------------------

def _connection() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {DB_PATH.resolve()}. Make sure the generator script was executed first."
        )
    return sqlite3.connect(DB_PATH)


def _exec_fetchall(query: str, params: Tuple[Union[str, int], ...] = ()) -> List[Tuple]:
    """Run a SELECT query and return *all* rows (as a list of tuples)."""
    with _connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows


def _exec_fetchone(query: str, params: Tuple[Union[str, int], ...] = ()) -> Tuple:
    """Run a SELECT query that should yield exactly one row."""
    rows = _exec_fetchall(query, params)
    if not rows:
        raise ValueError("Requested data not found in database.")
    return rows[0]

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

# 1. Core tools (actually required to reach the correct answer)


def resolve_year_descriptor(descriptor: str) -> int:
    """
    Given a *year descriptor* such as "2012" or "2017 and thereafter", return
    the internal surrogate key `year_id` used in the database.
    """
    query = "SELECT year_id FROM years WHERE descriptor = ? LIMIT 1;"
    (year_id,) = _exec_fetchone(query, (descriptor,))
    return int(year_id)


def get_commitments_for_year(year_id: int, commitment_type: str | None = None) -> List[int]:
    """
    Fetch all commitment amounts (in thousands USD) for a given `year_id`.

    Parameters
    ----------
    year_id : int
        Primary key obtained via `resolve_year_descriptor`.
    commitment_type : str | None, optional
        If provided, filters rows by commitment_type (e.g. "minimum"). If
        None, returns *all* commitment amounts for that year.
    """
    if commitment_type is None:
        query = (
            "SELECT amount_usd_thousands FROM sponsorship_commitments "
            "WHERE year_id = ?;"
        )
        params = (year_id,)
    else:
        query = (
            "SELECT amount_usd_thousands FROM sponsorship_commitments "
            "WHERE year_id = ? AND commitment_type = ?;"
        )
        params = (year_id, commitment_type)

    rows = _exec_fetchall(query, params)
    return [int(r[0]) for r in rows]


def get_all_minimum_commitments() -> List[int]:
    """Return *all* rows' amounts where commitment_type == 'minimum'."""
    query = (
        "SELECT amount_usd_thousands FROM sponsorship_commitments "
        "WHERE commitment_type = 'minimum';"
    )
    rows = _exec_fetchall(query)
    return [int(r[0]) for r in rows]


def sum_amounts(amounts: List[int]) -> int:
    """Utility: sum a list of integers (thousands USD) and return the total."""
    return int(sum(amounts))


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float], decimal_places: int = 1) -> str:
    """Return a formatted percentage string rounded to *decimal_places*."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    pct = (float(numerator) / float(denominator)) * 100.0
    fmt = "{:." + str(decimal_places) + "f}%"
    return fmt.format(round(pct, decimal_places))

# Convenience wrapper (not strictly necessary but helpful)

def calculate_total_minimum_commitments() -> int:
    """Sum all *minimum* commitment rows across all years."""
    return sum_amounts(get_all_minimum_commitments())

# ---------------------------------------------------------------------------
# 2. Distractor tools (perfectly valid yet irrelevant to the asked question)
# ---------------------------------------------------------------------------


def list_marketing_channels() -> List[Tuple[str, int]]:
    """Return a list of (channel_name, annual_spend_thousands) for all channels."""
    query = "SELECT channel_name, annual_spend_thousands FROM marketing_channels;"
    return [(str(n), int(v)) for n, v in _exec_fetchall(query)]


def get_marketing_channel_spend(channel_name: str) -> int:
    """Return the annual spend (in thousands USD) for a specific channel."""
    query = (
        "SELECT annual_spend_thousands FROM marketing_channels WHERE channel_name = ? LIMIT 1;"
    )
    (amount,) = _exec_fetchone(query, (channel_name,))
    return int(amount)


def list_commitment_types_for_year(year_descriptor: str) -> List[str]:
    """Return all commitment_type values present for a given year descriptor."""
    year_id = resolve_year_descriptor(year_descriptor)
    query = (
        "SELECT DISTINCT commitment_type FROM sponsorship_commitments WHERE year_id = ?;"
    )
    rows = _exec_fetchall(query, (year_id,))
    return [str(r[0]) for r in rows]
