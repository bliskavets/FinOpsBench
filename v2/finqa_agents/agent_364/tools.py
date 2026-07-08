#!/usr/bin/env python
"""
Step 3 – Tools definition
=========================
A minimal yet multi-step tool set that allows an agent to obtain the number that
answers the question:
    "What is the difference between the statutory tax rate and the effective tax rate for international operations in 2018?"

The information ultimately lives in the SQLite database produced by
`synthetic_db_generator.py`.  Agents are **not** allowed direct SQL access – they
must rely on the abstractions provided below.

We purposefully expose the data in two logical steps so that an agent has to:
  1. Discover / decide which *category* is relevant (using
     `list_financial_adjustment_categories`).
  2. Fetch the amount for that category in the requested year (using
     `get_tax_adjustment_amount`).

This creates at least a two-hop reasoning path instead of returning the final
answer in a single RPC call.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Union

# ---------------------------------------------------------------------------
# Helper – obtain a connection *every* time so that tools are stateless.
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at '{_DB_PATH.resolve()}', but it does not exist. "
            "Make sure to run synthetic_db_generator.py first."
        )
    return sqlite3.connect(str(_DB_PATH))


# ---------------------------------------------------------------------------
# Tool 1 – discover what kinds of tax adjustments exist in the database.
# ---------------------------------------------------------------------------

def list_financial_adjustment_categories() -> List[str]:
    """Return an alphabetically-sorted list of distinct adjustment categories.

    Example result: ["international_operations", "nondeductible_expenses", ...]
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT category FROM tax_adjustments ORDER BY category ASC;")
        rows = cur.fetchall()
        return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Tool 2 – fetch the numeric adjustment for a single (year, category) pair.
# ---------------------------------------------------------------------------

def get_tax_adjustment_amount(year: int, category: str) -> Union[float, None]:
    """Retrieve the adjustment amount for a given fiscal *year* and *category*.

    Returns the signed float if the record exists or `None` otherwise.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
              FROM tax_adjustments
             WHERE year = ? AND category = ?;
            """,
            (year, category),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


# What we want to expose when someone does `from tools import *`
__all__ = [
    "list_financial_adjustment_categories",
    "get_tax_adjustment_amount",
]
