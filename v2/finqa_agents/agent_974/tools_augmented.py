import sqlite3
from datetime import date
from typing import Dict, List, Tuple

"""
A richer tool layer that sits on top of the *augmented* synthetic database.
Each function encapsulates one small, well-defined query so that an agent
has to chain several calls in order to reach the final answer.

All numbers are expressed in *millions of USD*, exactly as stored in the DB.
"""

###############################################################################
# Internal helpers
###############################################################################

DB_PATH = "synthetic_finance.db"  # the augmented DB is written here by default


def _get_connection() -> sqlite3.Connection:
    """Open a **read-only** connection to the SQLite database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


###############################################################################
# Public tools – Currency metadata
###############################################################################

def list_all_currencies() -> List[Tuple[int, str, str]]:
    """Return a list of tuples (id, code, name) for *all* currencies in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, code, name FROM currencies ORDER BY code;")
        return cur.fetchall()


def get_currency_id(code: str) -> int:
    """Translate a 3-letter currency *code* (e.g. "EUR") into its numeric id."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM currencies WHERE code = ?;", (code.upper(),))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown currency code: {code}")
        return row[0]


###############################################################################
# Public tools – Impact figures
###############################################################################

def get_impact_for_currency_year(code: str, year: int) -> int:
    """Return the impact (in millions) for *one* currency and *one* year."""
    cid = get_currency_id(code)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT impact
            FROM impact_by_currency_year
            WHERE currency_id = ? AND year = ?;
            """,
            (cid, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No impact data for {code} in {year}")
        return row[0]


def list_years_with_data_for_currency(code: str) -> List[int]:
    """Enumerate every year for which *code* has an impact entry."""
    cid = get_currency_id(code)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM impact_by_currency_year WHERE currency_id = ? ORDER BY year;",
            (cid,),
        )
        return [row[0] for row in cur.fetchall()]


def get_yearly_total_impact(year: int) -> int:
    """Return the *pre-aggregated* total impact for a full year (all currencies)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT impact FROM yearly_totals WHERE year = ?;", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No yearly total stored for {year}")
        return row[0]


###############################################################################
# Public tools – Narrative helpers
###############################################################################

def get_revenue_exposure_currencies() -> List[str]:
    """
    Return the list of currency *codes* explicitly mentioned in the scenario as
    being material to the company's revenue exposure.  These are the currencies
    an analyst typically uses to build the "total impact" KPI.

    The list comes from domain knowledge / policy and is stored here so the
    agent can retrieve it programmatically instead of hard-coding values.
    """
    return ["BRL", "EUR", "GBP", "INR"]


###############################################################################
# Public tools – Exchange-rate distraction (not needed for the task)
###############################################################################

def get_usd_fx_rate(code: str, iso_date: str) -> float:
    """
    Get the USD exchange rate for a given currency *code* on *iso_date*
    (YYYY-MM-DD).  This tool is *irrelevant* for the current question but is
    provided to mimic a realistic financial toolkit.
    """
    cid = get_currency_id(code)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT usd_rate FROM exchange_rates WHERE currency_id = ? AND date = ?;",
            (cid, iso_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Rate not found – maybe the date is outside sample range?")
        return row[0]


__all__ = [
    "list_all_currencies",
    "get_currency_id",
    "get_impact_for_currency_year",
    "list_years_with_data_for_currency",
    "get_yearly_total_impact",
    "get_revenue_exposure_currencies",
    "get_usd_fx_rate",
]