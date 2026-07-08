"""tools_augmented.py – Extended toolset for the augmented synthetic
finance database.

All tools interact with the SQLite DB produced by
`synthetic_db_generator_augmented.py`.  Compared with the minimal version, the
schema is deeper (multiple tables, foreign keys).  The tools force the caller
(agent) to perform several hops to reach the final answer, i.e. fetch the
internal fiscal-year id, look up specific line items, then compute the desired
ratio.

Only a subset of these tools is strictly required to obtain the Return on
Assets for 2010, yet additional functions are exposed to increase the action
space and potential distraction for an autonomous agent.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Union

# Path to the SQLite database.  The harness sets FINANCE_DB_PATH before
# execution; otherwise we default to the filename created by the generator.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

###############################################################################
# Internal helpers (NOT exposed via __all__)
###############################################################################

def _get_connection() -> sqlite3.Connection:
    """Open a read-only connection to the database (shared cache)."""
    # SQLite URI trick to open read-only; fall back silently if that fails
    uri = f"file:{DB_PATH}?mode=ro&cache=shared"
    try:
        return sqlite3.connect(uri, uri=True)
    except sqlite3.OperationalError:
        # database might not exist yet or URI mode unsupported; open normally
        return sqlite3.connect(DB_PATH)


def _query_single_value(query: str, params: tuple) -> Union[int, float]:
    """Execute *query* expecting exactly one row / one column; return the value."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError("No result returned for SQL query.")
    return row[0]

###############################################################################
# Public tools
###############################################################################

def get_fiscal_year_id(year: int) -> int:
    """Return the surrogate primary key for *year* from `fiscal_year` table."""
    return int(
        _query_single_value(
            "SELECT id FROM fiscal_year WHERE year = ?;",
            (year,),
        )
    )


def get_income_statement_value(fiscal_year_id: int, line_item: str) -> float:
    """Fetch the *value_millions* for a given *line_item* (case insensitive)."""
    return float(
        _query_single_value(
            """
            SELECT value_millions
            FROM income_statement
            WHERE fiscal_year_id = ? AND LOWER(line_item) = LOWER(?);
            """,
            (fiscal_year_id, line_item),
        )
    )


def get_balance_sheet_value(fiscal_year_id: int, line_item: str) -> float:
    """Analogous helper for the balance-sheet table."""
    return float(
        _query_single_value(
            """
            SELECT value_millions
            FROM balance_sheet
            WHERE fiscal_year_id = ? AND LOWER(line_item) = LOWER(?);
            """,
            (fiscal_year_id, line_item),
        )
    )


# -------------------------- Distraction / Utility tools ---------------------

def list_income_statement_items(year: int) -> List[str]:
    """Return a list of all available line-item names in the income statement
    for *year*.  Mostly provided as a discovery helper (and distraction)."""
    fy_id = get_fiscal_year_id(year)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT line_item FROM income_statement WHERE fiscal_year_id = ?;",
        (fy_id,),
    )
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_financial_ratio_value(fiscal_year_id: int, ratio_name: str) -> float:
    """Return a pre-computed financial ratio (percentage) – *pure distraction*."""
    return float(
        _query_single_value(
            """
            SELECT value_percent
            FROM financial_ratios
            WHERE fiscal_year_id = ? AND LOWER(ratio_name) = LOWER(?);
            """,
            (fiscal_year_id, ratio_name),
        )
    )


# ----------------------------- Calculation tool ----------------------------

def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Generic helper to compute `numerator / denominator * 100` rounded.

    This generic version (instead of an explicit `calculate_return_on_assets`)
    forces the agent to map the concept of ROA to this more abstract
    calculation.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero when computing a percentage.")
    factor = (numerator / denominator) * 100.0
    return round(factor, decimals)

###############################################################################
# Re-export public names
###############################################################################
__all__ = [
    "get_fiscal_year_id",
    "get_income_statement_value",
    "get_balance_sheet_value",
    "list_income_statement_items",
    "get_financial_ratio_value",
    "compute_percentage",
]