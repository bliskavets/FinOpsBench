import sqlite3
import statistics
from typing import List, Optional, Tuple

"""
A richer but *noisier* set of tools that sit on top of the **augmented**
`synthetic_finance.db` produced by *synthetic_db_generator_augmented.py*.

The separation of concerns is intentional:
1. One needs to resolve an `asset_type_id` **first**;
2. Only then can numeric components such as `fx_impact` / `ending_aum` be
   fetched – this forces at least a two-hop reasoning chain.

Several extra (distractive) utilities are exposed as well; these play no role
in the shortest correct plan but look *plausibly* helpful so that an agent has
room to choose sub-optimal paths.
"""

DB_PATH = "synthetic_finance.db"  # default location

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################

def _connect():
    """Return a *new* SQLite connection (caller is responsible for closing)."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple) -> Optional[float]:
    """Utility to fetch a single (scalar) value as *float* or *None*."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

###############################################################################
# Public tools
###############################################################################

# -- Core navigation ---------------------------------------------------------

def get_asset_type_id(asset_type_name: str) -> Optional[int]:
    """Return the unique *asset_type_id* for the given *asset_type_name*.

    If the provided name does not exist in the DB, **None** is returned."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT asset_type_id FROM asset_types WHERE name = ?;", (asset_type_name,))
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])

# -- Concrete data access ----------------------------------------------------

def get_fx_impact(year: int, asset_type_id: int) -> Optional[float]:
    """Fetch the FX-impact (millions) for a given *(year, asset_type_id)*."""
    return _fetch_one(
        "SELECT fx_impact FROM fx_effects WHERE year = ? AND asset_type_id = ?;",
        (year, asset_type_id),
    )


def get_ending_aum(year: int, asset_type_id: int) -> Optional[float]:
    """Fetch the year-end AUM (millions) for a given *(year, asset_type_id)*."""
    return _fetch_one(
        "SELECT ending_aum FROM aum_components WHERE year = ? AND asset_type_id = ?;",
        (year, asset_type_id),
    )

# -- Supplementary (potentially distractive) utilities -----------------------

def get_market_change(year: int, asset_type_id: int) -> Optional[float]:
    """Return the market-appreciation component (millions)."""
    return _fetch_one(
        "SELECT market_change FROM aum_components WHERE year = ? AND asset_type_id = ?;",
        (year, asset_type_id),
    )


def list_available_asset_types() -> List[str]:
    """Return a list of *all* asset type names present in the DB."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM asset_types ORDER BY name;")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def get_average_daily_fx_rate(currency: str, start_date: str, end_date: str) -> Optional[float]:
    """Calculate the *average* daily FX-rate for *currency* between *start_date*
    and *end_date* (inclusive). Dates must be in YYYY-MM-DD format.

    The data live in `daily_fx_rates`, which is **completely irrelevant** to the
    primary question, but available for curious agents."""

    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rate FROM daily_fx_rates
         WHERE currency = ? AND date BETWEEN ? AND ?;
        """,
        (currency, start_date, end_date),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    if not rows:
        return None
    return float(statistics.mean(rows))

# -- Generic maths helpers (re-exported) -------------------------------------

def calculate_percentage(numerator: float, denominator: float) -> float:
    """Express *numerator* as a percentage of *denominator*."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero in percentage calculation.")
    return (numerator / denominator) * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with the specified decimal precision."""
    return f"{value:.{decimals}f}%"