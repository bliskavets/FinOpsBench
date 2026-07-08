import sqlite3
from pathlib import Path
from typing import List, Dict, Optional, Any

"""
A richer set of abstractions on top of the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

The design purposefully exposes information in fragmented form so that an
agent is forced to chain several tool calls together (e.g., aggregate four
quarterly rows to recover the 2010 annual interest-payment figure).

Functions whose names start with an underscore are internal helpers and are
*not* intended to be called by an LLM agent directly.
"""

###############################################################################
# Configuration                                                               #
###############################################################################
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _connect() -> sqlite3.Connection:
    """Create a read-only connection to the SQLite DB."""
    # `check_same_thread=False` makes the connection thread-friendly should the
    # runtime choose to execute tool calls concurrently.
    return sqlite3.connect(_DB_PATH, check_same_thread=False)


def _fetch_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = _connect()
    try:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()


def _fetch_one(query: str, params: tuple = ()) -> Optional[Any]:
    """Return the first column of the first row for the supplied query."""
    rows = _fetch_all(query, params)
    if not rows:
        return None
    return rows[0][0]

###############################################################################
# Interest-payment related tools (primary path to correct answer)            #
###############################################################################

def list_years_with_annual_interest() -> List[int]:
    """Return a sorted list of fiscal years that have ANNUAL interest-payment
    data recorded in the database (table `interest_payments_yearly`)."""
    rows = _fetch_all(
        "SELECT year FROM interest_payments_yearly ORDER BY year;"
    )
    return [row[0] for row in rows]


def get_annual_interest(year: int) -> Optional[float]:
    """Retrieve the interest paid (in millions USD) for a specific *year* if
    and only if that year appears in `interest_payments_yearly`.

    If the requested year does not exist, the function returns `None` rather
    than raising, nudging the agent to consider falling back to quarterly
    information.
    """
    return _fetch_one(
        "SELECT amount_million FROM interest_payments_yearly WHERE year = ?;",
        (year,),
    )


def list_quarters_for_year(year: int) -> List[int]:
    """List all quarters that have interest-payment data for *year*.

    Example
    -------
    >>> list_quarters_for_year(2010)
    [1, 2, 3, 4]
    """
    rows = _fetch_all(
        "SELECT quarter FROM interest_payments_quarterly WHERE year = ? ORDER BY quarter;",
        (year,),
    )
    return [row[0] for row in rows]


def get_quarterly_interest(year: int, quarter: int) -> Optional[float]:
    """Return the interest-payment amount (in millions) for a given *year* and
    *quarter*.

    If the specific (year, quarter) pair is missing, `None` is returned.
    """
    return _fetch_one(
        """
        SELECT amount_million
        FROM interest_payments_quarterly
        WHERE year = ? AND quarter = ?;
        """,
        (year, quarter),
    )

###############################################################################
# Supplementary / distractor tools                                            #
###############################################################################

def get_financial_statement_item(year: int, item_name: str) -> Optional[float]:
    """Fetch *value_million* for an arbitrary metric (e.g., revenue, net_income)
    from the `financial_statement_items` table. Mostly a red herring vis-à-vis
    the target question.
    """
    return _fetch_one(
        "SELECT value_million FROM financial_statement_items WHERE year = ? AND item = ?;",
        (year, item_name),
    )


def list_debt_issuances(min_amount: float = 0.0, max_amount: float = 10_000.0) -> List[Dict[str, Any]]:
    """Return basic details of debt issuances whose *amount_million* falls
    within the specified inclusive range. Provided primarily as a tempting
    distraction.
    """
    rows = _fetch_all(
        """
        SELECT id, issue_date, amount_million, coupon_percent, maturity_year
        FROM debt_issuances
        WHERE amount_million BETWEEN ? AND ?
        ORDER BY amount_million DESC;
        """,
        (min_amount, max_amount),
    )
    return [dict(row) for row in rows]  # Convert sqlite3.Row → dict for JSON-friendliness

###############################################################################
# End of file                                                                 #
###############################################################################