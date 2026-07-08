"""
tools_augmented.py – Helper functions the agent can invoke when the *augmented* synthetic_finance.db
is used.  These tools expose the database through a controlled, higher-level API instead of raw SQL.

The design goal is two-fold:
    1) Provide everything that is strictly required to arrive at the correct
       answer for the target question:
            "Is the long-term debt maturing in 2021 greater than 2022?"
    2) Offer additional, seemingly useful endpoints that may in fact be
       irrelevant or even misleading, thereby increasing the reasoning
       complexity for autonomous agents.

The underlying DB schema (see synthetic_db_generator_augmented.py) contains:
    • debt_instruments
    • maturity_schedule           (one row per instrument & year)
    • aggregated_debt_maturities  (official totals disclosed)
    • coupon_payments             (irrelevant for the task)
    • interest_rate_swaps         (irrelevant for the task)

IMPORTANT
---------
Agents are NOT allowed to execute arbitrary SQL.  All information has to be
retrieved through the public functions defined below.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple, Any

#--------------------------------------------------------------------
# Low-level helpers
#--------------------------------------------------------------------

_DEFAULT_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic database."""
    uri = f"file:{_DEFAULT_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

#--------------------------------------------------------------------
# Section 1 – Tools that are ACTUALLY required to reach the answer
#--------------------------------------------------------------------

def list_years_with_official_maturity_data() -> List[int]:
    """Return a sorted list of fiscal years for which *official* maturity totals
    are available (as presented in the company disclosure)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year
            FROM aggregated_debt_maturities
            ORDER BY year
            """
        )
        rows = cur.fetchall()
    return [int(r[0]) for r in rows]


def get_official_maturity_amount(year: int) -> float:
    """Return the *official* aggregate amount (USD millions) of long-term debt
    maturing in the specified year.  Raises ValueError if the year is absent."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_amount_mm
            FROM aggregated_debt_maturities
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Official maturity information not found for year {year}.")
    return float(row[0])


#--------------------------------------------------------------------
# Section 2 – Drill-down helpers (one extra hop away)
#--------------------------------------------------------------------

def list_debt_instruments_maturing_in_year(year: int) -> List[Tuple[int, str]]:
    """Return a list of (debt_id, instrument_name) for instruments whose principal
    comes due in the provided year.  This is derived from the maturity_schedule
    table and can be used for granular analysis or to cross-check the totals."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT d.debt_id, d.instrument_name
            FROM debt_instruments d
            JOIN maturity_schedule ms ON ms.debt_id = d.debt_id
            WHERE ms.year = ?
            ORDER BY d.debt_id
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [(int(r[0]), str(r[1])) for r in rows]


def get_instrument_maturity_amount(debt_id: int) -> float:
    """Return the amount (USD millions) that a specific instrument is scheduled to
    repay at maturity (single bullet) as stored in maturity_schedule."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM maturity_schedule
            WHERE debt_id = ?
            """,
            (debt_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Maturity amount not found for debt_id {debt_id}.")
    return float(row[0])


def get_instrument_overview(debt_id: int) -> Dict[str, Any]:
    """Return a dictionary with descriptive metadata about a particular debt
    instrument (name, coupon, issue year, maturity year, etc.).  Mostly
    informative; not necessary for answering the current question."""
    with _get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM debt_instruments WHERE debt_id = ?",
            (debt_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown debt instrument id {debt_id}.")
    return dict(row)

#--------------------------------------------------------------------
# Section 3 – Distractor helpers (may lead agents astray)
#--------------------------------------------------------------------

def get_raw_total_maturity_amount(year: int) -> float:
    """Return the *raw* sum of all maturity_schedule amounts for a given year —
    i.e. **without** the exclusion adjustments that management applied in the
    official disclosure.  Using this value blindly will yield the *wrong*
    comparison because 2022 contains an extra Eurobond that is not part of the
    reported long-term debt schedule.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_millions)
            FROM maturity_schedule
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    return float(row[0]) if row and row[0] is not None else 0.0


def get_total_coupon_payments_for_year(year: int) -> float:
    """Return aggregate coupon cash payments in a calendar year.  Entirely
    irrelevant for the maturity comparison but included to enlarge the tool
    surface."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_millions)
            FROM coupon_payments
            WHERE strftime('%Y', payment_date) = ?
            """,
            (str(year),),
        )
        row = cur.fetchone()
    return float(row[0]) if row and row[0] is not None else 0.0


#--------------------------------------------------------------------
# __all__ so that only vetted names are exposed when using wildcard import
#--------------------------------------------------------------------

__all__ = [
    # Core tools
    "list_years_with_official_maturity_data",
    "get_official_maturity_amount",
    # Granular helpers
    "list_debt_instruments_maturing_in_year",
    "get_instrument_maturity_amount",
    "get_instrument_overview",
    # Distractors
    "get_raw_total_maturity_amount",
    "get_total_coupon_payments_for_year",
]
