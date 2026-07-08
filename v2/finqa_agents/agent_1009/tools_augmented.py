import os
import sqlite3
from typing import List, Dict, Literal

"""
Extended toolset built on top of the *augmented* synthetic finance
SQLite database produced in step-5.  The helper functions here expose a
variety of read-only capabilities that an autonomous agent can chain in
order to obtain the information requested in the user task.  The design
intentionally contains both relevant and irrelevant tools so that correct
reasoning – rather than simple pattern matching – is required.
"""

###############################################################################
#  Low-level DB helper (NOT a public tool)
###############################################################################

def _fetch_single(
    query: str,
    params: tuple,
):
    """Run a read-only query expecting a *single* row / column result."""
    db_path = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for parameters: %s" % (params,))
    return row[0]

###############################################################################
#  Core tools (useful for the target question)
###############################################################################

def list_investment_categories() -> List[str]:
    """Return a list of all investment *categories* present in the database.

    Example categories include "AFS", "HTM", "TRADING", etc.  This helper is
    not strictly required to solve the task, but allows the agent to discover
    valid category identifiers programmatically.
    """
    db_path = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM investment_balances_average")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_average_investment_balance(year: int, category: str) -> float:
    """Return the *average* balance (in millions) for the specified category & year."""
    return float(
        _fetch_single(
            """
            SELECT avg_balance
            FROM investment_balances_average
            WHERE year = ? AND category = ?
            """,
            (year, category.upper()),
        )
    )


def get_period_end_investment_balance(year: int, category: str) -> float:
    """Return the *period-end* balance (in millions) for the specified category & year."""
    return float(
        _fetch_single(
            """
            SELECT ending_balance
            FROM investment_balances_period_end
            WHERE year = ? AND category = ?
            """,
            (year, category.upper()),
        )
    )


def compute_ratio_rounded(numerator: float, denominator: float, decimals: int = 3) -> float:
    """Utility tool: divide *numerator* by *denominator* and round to the requested precision."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return round(numerator / denominator, decimals)

###############################################################################
#  Supplementary / distractor tools (NOT needed for the correct answer)
###############################################################################

def get_interest_rate(date: str, tenor: str) -> float:
    """Return the interest rate for a given date (YYYY-MM-DD) and tenor (e.g. "5Y")."""
    return float(
        _fetch_single(
            """SELECT rate FROM interest_rate_curves WHERE curve_date = ? AND tenor = ?""",
            (date, tenor),
        )
    )


def list_derivative_trade_ids(limit: int = 10) -> List[str]:
    """Return up to *limit* arbitrary derivative trade identifiers (for exploration noise)."""
    db_path = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT trade_id FROM derivative_exposures LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_trade_mtm(trade_id: str) -> float:
    """Return the current mark-to-market (MTM) value for the specified derivative trade."""
    return float(
        _fetch_single(
            "SELECT mtm FROM derivative_exposures WHERE trade_id = ?", (trade_id,),
        )
    )
