import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List

"""
Tools (augmented set)
====================
High-level helper functions that sit on top of the *augmented* synthetic
finance database (created by ``synthetic_db_generator_augmented.py``).  The
interface intentionally exposes a handful of generic utilities and several
more specialised – yet mostly *irrelevant* – helpers so that an agent must
select and chain the correct calls to reach the answer.

Only *abstractions* over the SQL layer are provided – there is **no** direct
SQL execution tool.
"""

###############################################################################
# Configuration                                                               #
###############################################################################

DB_PATH = Path("synthetic_finance.db")  # default name used by the generator

###############################################################################
# Internal helpers (not exposed to the agent)                                 #
###############################################################################

def _connect() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the finance DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Make sure the synthetic "
            "database has been generated before calling the tools."
        )
    # read-only URI prevents accidental writes via the helper functions
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _fetchone(query: str, params: tuple):
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row


###############################################################################
# Public tools                                                                #
###############################################################################

def list_all_instruments() -> List[str]:
    """Return **all** instrument names present in the *instruments* table.

    (Mostly noise – useful only for discovery.)
    """
    query = "SELECT name FROM instruments ORDER BY name;"
    with _connect() as conn:
        cur = conn.execute(query)
        return [r[0] for r in cur.fetchall()]


def search_instrument_names(keyword: str) -> List[str]:
    """Case-insensitive substring search over instrument names."""
    query = "SELECT name FROM instruments WHERE LOWER(name) LIKE LOWER(?) ORDER BY name;"
    pattern = f"%{keyword}%"
    with _connect() as conn:
        cur = conn.execute(query, (pattern,))
        return [r[0] for r in cur.fetchall()]


def get_amount_for_instrument_year(instrument_name: str, fiscal_year: int) -> float:
    """Retrieve the amount (in millions of currency units) due for a specific
    *instrument* in a given *fiscal_year*.

    The value is returned **as stored** in the database – typically USD for the
    relevant instruments, but callers must not assume this for arbitrary
    instruments.  Currency-conversion helpers are provided separately.
    """
    # First, resolve the *instrument_id* (unique).
    row = _fetchone(
        "SELECT instrument_id FROM instruments WHERE LOWER(name)=LOWER(?) LIMIT 1;",
        (instrument_name,),
    )
    if row is None:
        raise ValueError(f"Instrument '{instrument_name}' not found.")
    instrument_id = row[0]

    row = _fetchone(
        """
        SELECT amount_mn, currency
        FROM debt_payments
        WHERE instrument_id=? AND fiscal_year=?
        LIMIT 1;""",
        (instrument_id, fiscal_year),
    )
    if row is None:
        raise ValueError(
            f"No payment record found for '{instrument_name}' in {fiscal_year}."
        )
    amount, ccy = row
    # If non-USD we purposefully *do not* auto-convert; the caller must do so.
    return float(amount)


def sum_category_payments(category: str, fiscal_year: int) -> float:
    """Return the total *USD* amount across all instruments within a *category*
    for the specified *fiscal_year*.

    Records that are not stored in USD are ignored (simplification).
    This helper exists mainly as a distraction.
    """
    query = (
        """
        SELECT SUM(dp.amount_mn)
        FROM debt_payments AS dp
        JOIN instruments AS i ON i.instrument_id = dp.instrument_id
        WHERE LOWER(i.category) = LOWER(?) AND dp.fiscal_year = ? AND dp.currency='USD';
        """
    )
    row = _fetchone(query, (category, fiscal_year))
    return float(row[0]) if row and row[0] is not None else 0.0


def get_fx_rate(date_iso: str, from_ccy: str, to_ccy: str) -> float:
    """Return the FX rate for *from_ccy → to_ccy* on *date_iso* (YYYY-MM-DD).

    Pure distraction – **not needed** for the target question.
    """
    # Validate date format early for nicer errors
    try:
        datetime.fromisoformat(date_iso)
    except ValueError as e:
        raise ValueError("date_iso must be YYYY-MM-DD") from e

    row = _fetchone(
        """
        SELECT rate FROM fx_rates
        WHERE fx_date=? AND from_ccy=? AND to_ccy=?
        LIMIT 1;""",
        (date_iso, from_ccy.upper(), to_ccy.upper()),
    )
    if row is None:
        raise ValueError("FX rate not found for requested pair/date.")
    return float(row[0])


def compute_ratio(numerator: float, denominator: float, digits: int = 2) -> float:
    """Return *numerator / denominator* rounded to *digits* decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return round(numerator / denominator, digits)
