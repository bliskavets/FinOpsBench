import os
import sqlite3
from typing import Optional

"""
A collection of high-level helper functions ("tools") that an agent can call to
retrieve information from the synthetic finance database and perform basic
calculations.

Every function is intentionally narrow in scope so that an agent has to invoke
several tools – and therefore chain some reasoning steps – in order to solve
non-trivial tasks such as the one in the current scenario.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_single_value(query: str, params: Optional[tuple] = None) -> float:
    """Execute *query* and return the first column of the first row as a float."""
    params = params or ()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    if row is None:
        raise ValueError("Query returned no results – check the input arguments.")
    value = float(row[0])
    conn.close()
    return value


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_debt_due_within_12_months() -> float:
    """Return the amount of debt (in $ millions) that matures within the next 12 months.

    In the synthetic dataset this corresponds to the row whose *year_label* is
    exactly the calendar year immediately following the balance-sheet date
    ("2006").
    """
    return _fetch_single_value(
        "SELECT amount_millions FROM debt_maturity WHERE year_label = ?", ("2006",)
    )


def get_total_company_debt() -> float:
    """Return the total outstanding debt of the company (in $ millions)."""
    return _fetch_single_value(
        "SELECT amount_millions FROM debt_maturity WHERE year_label = ?", ("total",)
    )


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Return *part* as a percentage of *whole* rounded to *decimals* places."""
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero to calculate percentage.")
    return round(part / whole * 100.0, decimals)
