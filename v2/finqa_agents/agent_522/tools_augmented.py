"""tools_augmented.py – Rich toolset built on top of the *augmented* synthetic_finance.db

The goal of this toolkit is to expose **small, single-purpose helpers** that an
agent can chain together to work out facts hidden in the database.  None of the
functions return the final answer directly – the agent has to combine two or
more of them.

All monetary figures ultimately need to be expressed in *millions of USD* for
comparison, therefore separate tools are provided to:
  • map region names ↔ IDs
  • read the raw sales rows (amount + unit + currency)
  • convert a numeric amount from its original *unit* (million/billion) to the
    canonical "millions"
  • convert a value denominated in an arbitrary currency into USD, using the
    year-specific exchange rate stored in the DB

A few extra helper tools are exported as distractors – they are **not** needed
for solving the current task but make the environment more realistic and
increase the branching factor for planning.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internal helpers – NOT exposed to the agent
###############################################################################

def _ro_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Run synthetic_db_generator_augmented.py first."
        )
    uri = f"file:{DB_PATH.as_posix()}?immutable=1"  # read-only
    return sqlite3.connect(uri, uri=True)


def _unit_to_multiplier(unit: str) -> float:
    """Map textual unit (million/billion) to its numeric multiplier in millions."""
    u = unit.lower().strip()
    if u.startswith("million"):
        return 1.0          # already expressed *in millions*
    if u.startswith("billion"):
        return 1_000.0      # billions → millions (1B = 1000M)
    raise ValueError(f"Unknown unit '{unit}'.")

###############################################################################
# TOOLS – The following functions are exposed to a ToolCallingAgent.
###############################################################################

def list_available_regions() -> List[str]:
    """Return the list of *region names* present in the consumer-packaging table."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT r.region_name
            FROM consumer_packaging_sales c
            JOIN region r USING (region_id)
            ORDER BY r.region_name;
            """
        )
        return [row[0] for row in cur.fetchall()]


def get_region_id(region_name: str) -> int:
    """Translate a human-readable *region name* into its internal region_id."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT region_id FROM region WHERE lower(region_name) = lower(?);",
            (region_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Region '{region_name}' not found in DB.")
        return int(row[0])


def get_consumer_packaging_sales_raw(region_id: int, year: int) -> Tuple[float, str, str]:
    """Fetch the *raw* sales tuple (amount, unit, currency) for a (region, year).

    Returns
    -------
    amount : float
        Numeric amount as stored in DB (e.g. 2.5).
    unit : str
        Textual unit ("million" or "billion").
    currency_code : str
        ISO-style currency code (e.g. "USD", "EUR").
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount, unit, currency_code
            FROM consumer_packaging_sales
            WHERE region_id = ? AND year = ?;
            """,
            (region_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No consumer-packaging sales for region_id {region_id} in year {year}."
            )
        amount, unit, currency = row
        return float(amount), unit, currency


def convert_unit_to_millions(amount: float, unit: str) -> float:
    """Convert *amount* expressed in `unit` (million/billion) → *millions*."""
    multiplier = _unit_to_multiplier(unit)
    return amount * multiplier


def convert_currency_to_usd(value: float, currency_code: str, year: int) -> float:
    """Convert a monetary *value* denominated in `currency_code` to USD, using the
    year-specific rate stored in the DB.  The *value* is assumed to already be
    in *millions* of the original currency; result is millions of USD.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT rate_to_usd
            FROM exchange_rate
            WHERE year = ? AND currency_code = ?;
            """,
            (year, currency_code),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No exchange-rate found for {currency_code} in {year}."
            )
        rate = float(row[0])
        return value * rate

###############################################################################
# NOISE / DISTRACTOR TOOLS – *not* useful for the current question.
###############################################################################

def get_industrial_packaging_sales(region_name: str, year: int) -> Dict[str, float]:
    """Return industrial-packaging sales for the given region/year (noise tool)."""
    r_id = get_region_id(region_name)
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount, unit, currency_code
            FROM industrial_packaging_sales
            WHERE region_id = ? AND year = ?;
            """,
            (r_id, year),
        )
        row = cur.fetchone()
        if row is None:
            # Silently return empty dict – avoids hard failure and tempts the agent.
            return {}
        amount, unit, currency = row
        amount_m = convert_unit_to_millions(amount, unit)
        usd_m = convert_currency_to_usd(amount_m, currency, year)
        return {"sales_millions_usd": usd_m}


def list_currencies() -> List[str]:
    """List all currency codes defined in the DB (noise/helper)."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM currency ORDER BY code;")
        return [row[0] for row in cur.fetchall()]