import sqlite3
from typing import List, Optional

"""
Augmented toolset (step 6)
-------------------------
These helpers sit on top of the *augmented* synthetic_finance.db created in
`synthetic_db_generator_augmented.py`.  A few guiding principles:

1. The **minimal path** to the correct answer needs *at least two hops*:
      a. fetch the 2008 restricted-stock *expense* figure;            ┐
      b. fetch the ESP plan *max purchase percentage* policy;         │──> combine & compute answer
      c. compute the percentage and format the monetary amount.       ┘

2. We also expose a handful of **distractor / auxiliary** functions that look
   plausible yet are *not* required to solve the task.  This widens the search
   space for an LLM-based agent and makes the environment more challenging.

All monetary amounts are expressed *in millions of dollars* unless stated
otherwise.
"""

DB_PATH = "synthetic_finance.db"  # default location

###########################################################################
# Core tools (sufficient – when combined – to obtain the correct answer)  #
###########################################################################

def get_restricted_stock_figure(year: int, figure_type: str) -> float:
    """Return the amount (in millions) for the specified restricted-stock figure.

    Parameters
    ----------
    year : int
        Fiscal year, e.g. 2008.
    figure_type : str
        One of the figure types stored in `restricted_stock_figures`,
        such as "expense", "unrecognised", "vested_value", …
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million
              FROM restricted_stock_figures
             WHERE year = ? AND figure_type = ?
            """,
            (year, figure_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No {figure_type!r} data found for year {year}.")
        return float(row[0])


def get_esp_policy_value(policy_name: str) -> float:
    """Retrieve a numeric value from the ESP (Employee Stock Purchase) policy.

    For this task the policy of interest is *max_purchase_percentage* which is
    20, but the caller can request any other policy placed in the table.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT policy_value FROM esp_plan_policy WHERE policy_name = ?;",
            (policy_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"ESP policy {policy_name!r} not found.")
        return float(row[0])


def compute_percentage_of_amount(amount_million: float, percentage: float) -> float:
    """Return *percentage* % of *amount_million* (precision kept to 4 decimals)."""
    return round(amount_million * (percentage / 100.0), 4)


def format_million_amount(amount_million: float, precision: int = 2) -> str:
    """Human-readable formatting: "$ X.XX million"."""
    return f"$ {amount_million:.{precision}f} million"

###########################################################################
# Auxiliary / distractor tools                                             #
###########################################################################

def list_restricted_stock_figure_types(year: Optional[int] = None) -> List[str]:
    """List distinct *figure_type* values.

    If *year* is given, the list is restricted to that fiscal year; otherwise
    all years are considered.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        if year is None:
            cur.execute("SELECT DISTINCT figure_type FROM restricted_stock_figures;")
        else:
            cur.execute(
                "SELECT DISTINCT figure_type FROM restricted_stock_figures WHERE year = ?;",
                (year,),
            )
        return [r[0] for r in cur.fetchall()]


def list_policy_names() -> List[str]:
    """Return the names of all ESP plan policies available in the DB."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT policy_name FROM esp_plan_policy;")
        return [r[0] for r in cur.fetchall()]


def get_misc_financial_metric(year: int, metric_name: str) -> float:
    """Fetch an arbitrary metric from *misc_financials* (pure distraction)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_value
              FROM misc_financials
             WHERE year = ? AND metric_name = ?;
            """,
            (year, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Metric not found – possibly a wrong combination.")
        return float(row[0])
