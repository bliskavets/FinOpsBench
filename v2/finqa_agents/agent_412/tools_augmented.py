"""tools_augmented.py – Human-readable tool layer that sits on top of the
augmented synthetic SQLite finance database created by
`synthetic_db_generator_augmented.py`.

Each function is intentionally narrow in scope so that solving the end
question requires an agent to combine multiple tools (multi-hop
reasoning).  Several additional, distracting helper tools are exported
as well – these surface plausible but ultimately irrelevant data so that
an uninformed strategy might be led astray.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Sequence, Union

# ---------------------------------------------------------------------------
# Location of the SQLite database.  An environment variable may override this
# so that unit-tests can point to a temporary path.
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal DB helpers (NOT exported)
# ---------------------------------------------------------------------------

def _open_conn():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance DB not found. Expected at '{DB_PATH}'."
        )
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# 1) Instrument discovery & filtering tools
# ---------------------------------------------------------------------------

def list_instruments_by_rate_type(rate_type: str) -> List[str]:
    """Return a list of *instrument_code*s whose **rate_type** matches the
    supplied value (e.g. "floating", "fixed").

    The function is agnostic to case and trims surrounding whitespace.
    """
    if not isinstance(rate_type, str):
        raise ValueError("rate_type must be a string, e.g. 'floating'.")

    rate_type = rate_type.strip().lower()
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT instrument_code
              FROM debt_instruments
             WHERE lower(rate_type) = ?
            ORDER BY instrument_code;
            """,
            (rate_type,),
        )
        return [row[0] for row in cur.fetchall()]


def list_instruments_maturing_in(year: Union[int, str]) -> List[str]:
    """Return *instrument_code*s whose *maturity_year* equals **year**."""
    try:
        year_int = int(year)
    except Exception as exc:
        raise ValueError("year must be convertible to int YYYY") from exc

    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT instrument_code
              FROM debt_instruments
             WHERE maturity_year = ?
            ORDER BY instrument_code;
            """,
            (year_int,),
        )
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# 2) Payment querying tools
# ---------------------------------------------------------------------------

def get_payment_for_instrument_year(instrument_code: str, year: Union[int, str]) -> float:
    """Return *amount_million* (USD) for **instrument_code** in a given **year**.
    Raises an error if no matching schedule row exists.
    """
    if not isinstance(instrument_code, str):
        raise ValueError("instrument_code must be a string.")

    try:
        year_int = int(year)
    except Exception as exc:
        raise ValueError("year must be convertible to int YYYY") from exc

    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million
              FROM payment_schedule ps
              JOIN debt_instruments di ON di.instrument_id = ps.instrument_id
             WHERE di.instrument_code = ?
               AND ps.payment_year   = ?;
            """,
            (instrument_code, year_int),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"No payment found for instrument '{instrument_code}' in year {year_int}."
        )

    return float(row[0])


def aggregate_payments(instrument_codes: Sequence[str], year: Union[int, str]) -> float:
    """Sum the *amount_million* values for **instrument_codes** in **year**.

    Returns 0.0 if none of the provided codes has a scheduled payment in
    the given year.
    """
    try:
        year_int = int(year)
    except Exception as exc:
        raise ValueError("year must be convertible to int YYYY") from exc

    if not instrument_codes:
        return 0.0

    placeholders = ",".join("?" for _ in instrument_codes)
    params = list(instrument_codes) + [year_int]

    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT SUM(ps.amount_million)
              FROM payment_schedule ps
              JOIN debt_instruments di ON di.instrument_id = ps.instrument_id
             WHERE di.instrument_code IN ({placeholders})
               AND ps.payment_year = ?;
            """,
            params,
        )
        result = cur.fetchone()[0]

    return float(result or 0.0)


# ---------------------------------------------------------------------------
# 3) Numeric helpers (pure functions; DB independent)
# ---------------------------------------------------------------------------

def sum_amounts(amounts: Sequence[Union[int, float]]) -> float:
    """Return the numeric sum of the provided *amounts* list."""
    try:
        return float(sum(float(a) for a in amounts))
    except Exception as exc:
        raise ValueError("all elements must be numeric") from exc


def compute_ratio(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Compute *numerator / denominator* rounded to two decimals."""
    num = float(numerator)
    den = float(denominator)
    if den == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    return round(num / den, 2)


# ---------------------------------------------------------------------------
# 4) Distractor tools (not required to answer the question)
# ---------------------------------------------------------------------------

def list_fixed_rate_instruments() -> List[str]:
    """Return all instrument codes whose *rate_type* is 'fixed'."""
    return list_instruments_by_rate_type("fixed")


def get_average_payment_for_instrument(instrument_code: str) -> float:
    """Return the mean of all scheduled payments for *instrument_code*."""
    if not isinstance(instrument_code, str):
        raise ValueError("instrument_code must be a string.")
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(amount_million)
              FROM payment_schedule ps
              JOIN debt_instruments di ON di.instrument_id = ps.instrument_id
             WHERE di.instrument_code = ?;
            """,
            (instrument_code,),
        )
        row = cur.fetchone()
    return float(row[0] or 0.0)


# ---------------------------------------------------------------------------
# Public export list – the agent will only see these names & docstrings.
# ---------------------------------------------------------------------------
__all__ = [
    # Core, useful tools
    "list_instruments_by_rate_type",
    "list_instruments_maturing_in",
    "get_payment_for_instrument_year",
    "aggregate_payments",
    "sum_amounts",
    "compute_ratio",
    # Distractors
    "list_fixed_rate_instruments",
    "get_average_payment_for_instrument",
]