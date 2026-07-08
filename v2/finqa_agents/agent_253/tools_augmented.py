"""tools_augmented.py – A richer tool-set that works with the
augmented synthetic_finance.db built in step 5.

The tools deliberately expose only *small*, composable operations so that an
agent has to call several of them in order to answer the question.  None of the
functions return the final answer outright; instead they must be chained.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Any, Optional

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (kept internal – not intended as tools for the agent)
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a SQLite connection with `row_factory=dict` convenience."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # enables name-based column access
    return conn


# ---------------------------------------------------------------------------
# TOOL 1 – discover available regions
# ---------------------------------------------------------------------------

def list_regions() -> List[str]:
    """Return the list of region names stored in the database."""
    with _connect() as conn:
        rows = conn.execute("SELECT name FROM regions ORDER BY name").fetchall()
        return [row["name"] for row in rows]


# ---------------------------------------------------------------------------
# TOOL 2 – get the *internal* identifier for a region
# ---------------------------------------------------------------------------

def get_region_id(region_name: str) -> Optional[int]:
    """Return the numeric ID corresponding to the supplied region name.

    Parameters
    ----------
    region_name : str
        Example: "International" (case-insensitive)

    Returns
    -------
    int | None
        Region identifier or *None* if the region does not exist.
    """
    with _connect() as conn:
        row = conn.execute(
            "SELECT id FROM regions WHERE lower(name) = lower(?)",
            (region_name,),
        ).fetchone()
        return None if row is None else int(row["id"])


# ---------------------------------------------------------------------------
# TOOL 3 – enumerate all period ranges present in the DB
# ---------------------------------------------------------------------------

def list_periods() -> List[Dict[str, int]]:
    """Return every (start_year, end_year) pair that defines a period."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT start_year, end_year FROM periods ORDER BY start_year"
        ).fetchall()
        return [dict(start_year=r["start_year"], end_year=r["end_year"]) for r in rows]


# ---------------------------------------------------------------------------
# TOOL 4 – obtain the unique period identifier for a given year span
# ---------------------------------------------------------------------------

def get_period_id(start_year: int, end_year: int) -> Optional[int]:
    """Return the internal *period_id* covering the requested span, if any."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT id FROM periods WHERE start_year = ? AND end_year = ?",
            (start_year, end_year),
        ).fetchone()
        return None if row is None else int(row["id"])


# ---------------------------------------------------------------------------
# TOOL 5 – retrieve a projection entry (amount + currency)
# ---------------------------------------------------------------------------

def get_projection(region_id: int, period_id: int) -> Optional[Dict[str, Any]]:
    """Return the benefit-projection for *region* & *period* if it exists.

    The dict contains: amount (float, as stored) and currency (str).
    """
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT amount, currency
              FROM benefit_projections
             WHERE region_id = ? AND period_id = ?
            """,
            (region_id, period_id),
        ).fetchone()
        if row is None:
            return None
        return {"amount": float(row["amount"]), "currency": row["currency"]}


# ---------------------------------------------------------------------------
# TOOL 6 – look up an FX rate (pure helper, can mislead the agent)
# ---------------------------------------------------------------------------

def get_fx_rate(year: int, from_currency: str, to_currency: str) -> Optional[float]:
    """Return the exchange-rate *from_currency*→*to_currency* for a given year.

    Simplification: only one rate per year exists in the DB.  If currencies
    are identical the rate is 1.0.  Returns *None* when no rate is found.
    """
    if from_currency.upper() == to_currency.upper():
        return 1.0
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT rate
              FROM exchange_rates
             WHERE year = ? AND lower(from_currency) = lower(?)
                   AND lower(to_currency) = lower(?)
            """,
            (year, from_currency, to_currency),
        ).fetchone()
        return None if row is None else float(row["rate"])


# ---------------------------------------------------------------------------
# TOOL 7 – convert a monetary amount into USD (if required)
# ---------------------------------------------------------------------------

def convert_to_usd(amount: float, year: int, currency: str) -> float:
    """Convert *amount* (in *currency*) into USD for the given *year*.

    If the currency is already USD, the original amount is returned.
    """
    rate = get_fx_rate(year, currency, "USD")
    if rate is None:
        raise ValueError(
            f"No FX rate {currency}→USD for year {year} present in the database"
        )
    return round(amount * rate, 6)  # retain ample precision for subsequent ops


# ---------------------------------------------------------------------------
# TOOL 8 – derive the average annual amount from a multi-year total
# ---------------------------------------------------------------------------

def calculate_average_annual(amount: float, start_year: int, end_year: int) -> float:
    """Return *amount* divided evenly across the inclusive year span.

    The value is rounded to two decimals, matching typical financial reporting.
    """
    num_years = end_year - start_year + 1
    if num_years <= 0:
        raise ValueError("end_year must not precede start_year")
    return round(amount / num_years, 2)


__all__ = [
    "list_regions",
    "get_region_id",
    "list_periods",
    "get_period_id",
    "get_projection",
    "get_fx_rate",
    "convert_to_usd",
    "calculate_average_annual",
]