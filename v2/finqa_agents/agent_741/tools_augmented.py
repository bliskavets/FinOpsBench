import sqlite3
from functools import lru_cache
from typing import Tuple, List, Dict

"""
Extended tool set that works with the *augmented* synthetic_finance.db produced
by synthetic_db_generator_augmented.py.

Schema recap
------------
commitments(year INTEGER,
            commitment_type TEXT,
            amount REAL,          -- *nominal* amount in native currency
            currency TEXT,        -- ISO-4217, e.g. USD / EUR / GBP
            PRIMARY KEY(year, commitment_type))

fx_rates(fx_date TEXT,           -- YYYY-MM-DD (reporting date)
         currency TEXT,
         usd_rate REAL,          -- 1 unit <currency>   →   usd_rate USD
         PRIMARY KEY(fx_date, currency))

The agent must usually:
  1. obtain the nominal amount & currency of a commitment line item;
  2. look-up the relevant FX rate for the reporting date;
  3. convert the nominal amount → USD;
  4. aggregate the USD figures to derive totals / percentages.

The tools below expose **small, single-purpose** abstractions that encourage
multi-hop reasoning.  We deliberately avoid giving a one-shot "give me the
answer" helper.
"""

###############################################################################
# Low-level helpers (internal)
###############################################################################

_DB_PATH = "synthetic_finance.db"  # default path used across the repo

def _get_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection (prevents accidental writes)."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

###############################################################################
# Cached data access layers
###############################################################################

@lru_cache(maxsize=None)
def _cached_commitment(year: int, commitment_type: str) -> Tuple[float, str]:
    """Return ``(amount, currency)`` for the specific commitment record."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount, currency
            FROM commitments
            WHERE year = ? AND commitment_type = ?;
            """,
            (year, commitment_type),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data for {commitment_type!r} in {year}.")
    return row  # (amount, currency)


@lru_cache(maxsize=None)
def _cached_fx_rate(fx_date: str, currency: str) -> float:
    """Return USD rate for *currency* on *fx_date* (YYYY-MM-DD)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT usd_rate
            FROM fx_rates
            WHERE fx_date = ? AND currency = ?;
            """,
            (fx_date, currency),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"FX rate for {currency} on {fx_date} not found.")
    return row[0]

###############################################################################
# Public tool functions (exposed to the agent) ––– SINGLE-PURPOSE BY DESIGN
###############################################################################

def list_commitment_types(year: int) -> List[str]:
    """Return a list of all commitment categories available for *year*."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT commitment_type FROM commitments WHERE year = ?;",
            (year,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_commitment_amount(year: int, commitment_type: str) -> Tuple[float, str]:
    """Return (amount, currency) *as stored* for the given line-item."""
    return _cached_commitment(year, commitment_type)


def get_fx_rate_for_year(year: int, currency: str) -> float:
    """Convenience wrapper that assumes the reporting date is 31-May of *year*."""
    return _cached_fx_rate(f"{year}-05-31", currency)


def convert_to_usd(amount: float, currency: str, year: int) -> float:
    """Convert *amount* in <currency> to USD using year-end reporting FX rate."""
    rate = get_fx_rate_for_year(year, currency)
    return amount * rate


def get_commitment_amount_usd(year: int, commitment_type: str) -> float:
    """Return USD-converted amount for the specified commitment item.

    This uses convert_to_usd under the hood but still leaves the agent needing
    to aggregate the values and compute percentages.
    """
    amount, currency = get_commitment_amount(year, commitment_type)
    return convert_to_usd(amount, currency, year)

###############################################################################
# Additional *distractor* helpers (not needed for the optimal plan)
###############################################################################

def get_average_fx_rate(year: int, currency: str) -> float:
    """Return the *same* FX rate as of 31-May (identical to get_fx_rate_for_year).

    Exists solely to add noise: an unaware agent might waste calls here.
    """
    # Re-use the same rate; in real life this may differ but is irrelevant here
    return get_fx_rate_for_year(year, currency)


def get_commitments_by_currency(year: int, currency: str) -> Dict[str, float]:
    """Return a mapping {commitment_type: amount} for all rows booked in *currency*.

    Primarily a distractor – the optimal solution does not require filtering by
    currency first.  It can still be useful if an agent decides to group things
    by currency before conversion.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT commitment_type, amount
            FROM commitments
            WHERE year = ? AND currency = ?;
            """,
            (year, currency),
        )
        rows = cur.fetchall()
    return {ctype: amt for ctype, amt in rows}