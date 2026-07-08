#!/usr/bin/env python3
"""
Tools for the *non-augmented* synthetic environment (step 3).
Each tool is a small, self-contained function that an agent can call
in order to retrieve pieces of information or perform an elementary
calculation that will eventually lead to the final answer.

The tools purposely expose only high-level, human-readable operations;
direct SQL access is NOT offered.  This nudges an agent to reason about
which specific facts it needs and to combine several tool calls in a
multi-hop fashion.
"""

import os
import sqlite3
from pathlib import Path
from typing import Union

# ---------------------------------------------------------------------------
# Helper – locate the database file.  By default we assume it lives in the
# current working directory under the canonical name *synthetic_finance.db*.
# A different path can be supplied via the environment variable
# `SYNTHETIC_FINANCE_DB` so that the same code works for both the simple and
# augmented setups.
# ---------------------------------------------------------------------------

_DB_PATH = Path(os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db"))

# ---------------------------------------------------------------------------
# Low-level internal helper (not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_amount(fiscal_year: int, metric: str) -> float:
    """Return *amount_mn* from *capital_structure* for the given metric/year."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database not found at {_DB_PATH}. Did you run the generator?"
        )
    conn = sqlite3.connect(str(_DB_PATH))
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_mn
          FROM capital_structure
         WHERE fiscal_year = ?
           AND metric       = ?
        """,
        (fiscal_year, metric),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"Metric '{metric}' for FY{fiscal_year} not found in DB.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Public TOOLS (the ones the agent is allowed to call)
# ---------------------------------------------------------------------------

def get_total_debt(fiscal_year: int) -> float:
    """Return *total debt* (in millions) for the specified fiscal year."""
    return _fetch_amount(fiscal_year, "total_debt")


def get_current_portion_long_term_debt(fiscal_year: int) -> float:
    """Return *current portion of long-term debt* (in millions) for the given year."""
    return _fetch_amount(fiscal_year, "current_portion_long_term_debt")


def calculate_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 1) -> float:
    """Compute and round *part / whole* · 100 to *decimals* decimal places.

    Example
    -------
    >>> calculate_percentage(2131, 6049, 1)
    35.2
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` is zero; percentage is undefined.")
    pct = float(part) / float(whole) * 100
    return round(pct, decimals)
