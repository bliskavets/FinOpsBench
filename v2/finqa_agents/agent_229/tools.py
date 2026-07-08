#!/usr/bin/env python3
"""
tools.py

A minimal set of callable tools the agent can leverage to answer the
question: «What was the percentage change in the allowance for
uncollectible accounts from year-end 2003 to 2004?»

The synthetic DB (created by ``synthetic_db_generator.py``) contains a
single table ``allowance_summary`` with columns
    year INTEGER PRIMARY KEY
    allowance_eoy_usd REAL

For multi-hop reasoning we expose two different abstractions instead of
one monolithic helper:
    1. ``fetch_allowance_eoy`` – retrieves the numeric year-end balance
       for a single year.
    2. ``compute_percentage_change`` – takes two numeric amounts and
       returns the percentage change as a signed string, rounded to the
       nearest integer percent.

With these two steps an agent must first gather the 2003 balance, then
the 2004 balance, and finally feed them into the calculation helper to
produce the final answer.
"""
import os
import sqlite3
from pathlib import Path
from typing import Union

# Default path expected by evaluation scripts.  An agent can override by
# setting the environment variable ``FINANCE_DB_PATH``.
DEFAULT_DB_PATH = Path(__file__).with_suffix(".db").with_name("synthetic_finance.db")

###############################################################################
# DB-access helper (kept private – not shown as a tool itself)
###############################################################################

def _get_db_connection():
    db_path = Path(os.getenv("FINANCE_DB_PATH", DEFAULT_DB_PATH))
    if not db_path.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {db_path}. Make sure to "
            "run synthetic_db_generator.py first or set FINANCE_DB_PATH."
        )
    return sqlite3.connect(db_path)

###############################################################################
# Public tool definitions
###############################################################################

def fetch_allowance_eoy(year: int) -> float:
    """Return the year-end allowance for uncollectible accounts for *year*.

    Example:   fetch_allowance_eoy(2004) -> 462.0
    """
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT allowance_eoy_usd FROM allowance_summary WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No allowance information found for year {year}.")
        return float(row[0])

def compute_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> str:
    """Compute percentage change from *old_value* to *new_value*.

    The result is rounded to the nearest whole percent and formatted with a
    sign (e.g. "-24%", "+6%", "0%").
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero to compute percentage change.")

    change = (new_value - old_value) / old_value * 100.0
    change_rounded = int(round(change))
    sign = "" if change_rounded < 0 else "+"
    return f"{sign}{change_rounded}%"