#!/usr/bin/env python3
"""
tools.py

A small collection of domain-specific helper functions ("tools") that an
external reasoning agent can invoke to retrieve just the information needed to
answer the question:

    "What is the average assets (in billions) for each of the firm's self-sponsored conduits?"

Each tool hides the underlying SQL queries so the agent interacts only with
high-level, human-readable abstractions.

The tools purposely expose *partial* information so that an agent must combine
results from at least two different calls (number of conduits + reported
assets) to reach the final answer, encouraging multi-hop reasoning.
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helper – obtain a connection to the synthetic database
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_conn() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic database."""
    # sqlite3 in Python standard library does not support explicit read-only
    # mode prior to 3.12, so we simply open a regular connection.  Since the
    # tools perform only SELECTs, no data will be modified.
    return sqlite3.connect(_DB_PATH)

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------


def list_self_sponsored_conduits() -> List[Tuple[int, str]]:
    """Return a list of (conduit_id, conduit_name) for all self-sponsored conduits.

    Example response:
        [(1, "Alpha Multi-Seller"), (2, "Bravo Multi-Seller"), ...]
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, name
        FROM   Conduits
        WHERE  is_self_sponsored = 1;
        """
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_reported_assets(year: Optional[int] = None) -> float:
    """Return the firm's reported total assets (in billions).

    If *year* is provided, the value for that fiscal year is returned.  If no
    year is supplied this function returns the most recent year available in
    the database.
    """
    conn = _get_conn()
    cur = conn.cursor()

    if year is None:
        cur.execute(
            "SELECT MAX(year) FROM FinancialStatements WHERE metric = 'assets';"
        )
        (year,) = cur.fetchone()

    cur.execute(
        """
        SELECT reported
        FROM   FinancialStatements
        WHERE  metric = 'assets' AND year = ?
        LIMIT  1;
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No reported assets found for year {year}.")
    return row[0]


# Optional: a convenience tool that returns *only* the count so an agent can
# choose between enumerating the list or directly obtaining the number.

def count_self_sponsored_conduits() -> int:
    """Return the total number of self-sponsored conduits."""
    return len(list_self_sponsored_conduits())
