import sqlite3
from typing import List, Tuple, Optional

"""
This module exposes a richer ‒ but deliberately more granular ‒ set of tools
for interacting with the augmented synthetic_finance.db database.

The value that ultimately matters for the target question (the *difference*
between the fair-value of the decommissioning trust securities and the sum of
deposits+earnings) is **not** provided directly.  Instead, an agent must:

1. Pull the fair-value component.
2. Pull the corresponding deposits component.
3. Compute the difference (fair_value − deposits).
4. Obtain the figures for both 2001 and 2002.
5. Compute the percentage change from 2001 to 2002.
6. Format the answer.

Additional utility & noise-inducing helpers are exposed so that sub-optimal
reasoning chains are possible.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Run a query that should return at most a single row.

    Returns the first row as a tuple or ``None`` if no result found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# Public tools that an external agent can call
# ---------------------------------------------------------------------------

def get_trust_fund_fair_value(company_name: str, year: int) -> float:
    """Return the fair value (USD millions) of the decommissioning trust
    securities for *company_name* and *year*.
    """
    row = _fetch_one(
        """
        SELECT tfc.fair_value
        FROM trust_fund_components tfc
        JOIN companies c ON c.id = tfc.company_id
        WHERE lower(c.name) = lower(?) AND tfc.year = ?
        """,
        (company_name, year),
    )
    if row is None:
        raise ValueError(f"No fair-value figure found for {company_name!r} in {year}.")
    return row[0]


def get_trust_fund_deposits(company_name: str, year: int) -> float:
    """Return the deposits+earnings amount (USD millions) of the decommissioning
    trust for *company_name* and *year*.
    """
    row = _fetch_one(
        """
        SELECT tfc.deposits
        FROM trust_fund_components tfc
        JOIN companies c ON c.id = tfc.company_id
        WHERE lower(c.name) = lower(?) AND tfc.year = ?
        """,
        (company_name, year),
    )
    if row is None:
        raise ValueError(f"No deposits figure found for {company_name!r} in {year}.")
    return row[0]


def calculate_trust_fund_difference(fair_value: float, deposits: float) -> float:
    """Compute *fair_value − deposits*.

    A positive number indicates an unrealised gain; a negative number indicates
    an unrealised loss.
    """
    return fair_value - deposits


def compute_percent_change(previous_value: float, current_value: float) -> float:
    """Compute the percentage change from *previous_value* (e.g. 2001) to
    *current_value* (e.g. 2002).

    Formula:
        (previous_value − current_value) / abs(current_value) × 100
    """
    if current_value == 0:
        raise ZeroDivisionError("current_value cannot be zero when computing percent change.")
    return (previous_value - current_value) / abs(current_value) * 100


def format_as_percent(value: float, rounding: int = 0) -> str:
    """Format a float ``value`` as a percentage string, rounded to *rounding*
    decimal places (defaults to 0).
    """
    if rounding is None:
        return f"{value}%"
    fmt = f"{{:.{rounding}f}}%" if rounding > 0 else "{:.0f}%"
    return fmt.format(round(value, rounding))

# ---------------------------------------------------------------------------
# Extraneous / distraction-prone helpers (optional for solving the task)
# ---------------------------------------------------------------------------

def list_all_companies() -> List[str]:
    """Return a list of all company names present in the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM companies ORDER BY name")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_company_segment(company_name: str) -> str:
    """Return the segment/industry classification of *company_name*.  Purely
    informational ‒ not needed for the target query but useful for misleading
    paths.
    """
    row = _fetch_one(
        "SELECT segment FROM companies WHERE lower(name) = lower(?)",
        (company_name,),
    )
    if row is None:
        raise ValueError(f"Company {company_name!r} not found.")
    return row[0]
