"""tools_augmented.py – Abstractions on top of the augmented synthetic_finance.db

The public interface exposes higher-level, *read-only* helper functions that an
agent can chain together in order to arrive at the answer (total capital lease
obligations for 2010-2011).  None of the helpers leak SQL details; each one is
purpose-built and human-readable.
"""

from __future__ import annotations

import sqlite3
from typing import List, Union, Dict

DB_PATH = "synthetic_finance.db"  # expected default location created by generator

###############################################################################
# Internal helpers (not exposed as tools)                                     #
###############################################################################

def _ro_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection (immutable)."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)

###############################################################################
# Core tools – required to reach the correct answer                            #
###############################################################################

def list_obligation_categories() -> List[str]:
    """Return the names of all obligation categories available in the DB."""
    cur = _ro_conn().cursor()
    cur.execute("SELECT name FROM obligations_category ORDER BY name ASC")
    rows = [r[0] for r in cur.fetchall()]
    cur.connection.close()
    return rows


def get_category_id(category_name: str) -> int:
    """Translate a human-friendly *category name* into its numeric id.

    Raises
    ------
    ValueError – if the category does not exist (case-insensitive search).
    """
    cur = _ro_conn().cursor()
    cur.execute(
        """
        SELECT id FROM obligations_category
        WHERE LOWER(name)=LOWER(?)
        """,
        (category_name,),
    )
    row = cur.fetchone()
    cur.connection.close()
    if row is None:
        raise ValueError(f"Unknown obligation category: {category_name}")
    return row[0]


def list_years_for_category(category_id: int) -> List[int]:
    """Return the list of fiscal years for which amounts exist for *category_id*."""
    cur = _ro_conn().cursor()
    cur.execute(
        """
        SELECT DISTINCT year
        FROM obligations_amounts
        WHERE category_id = ?
        ORDER BY year DESC
        """,
        (category_id,),
    )
    years = [r[0] for r in cur.fetchall()]
    cur.connection.close()
    return years


def get_obligation_amount(
    category_id: int,
    year: int,
    *,
    unit: str = "thousands",
) -> Union[int, float]:
    """Return the obligation amount for the given *category_id* and *year*.

    Parameters
    ----------
    unit : {"thousands", "millions"}
        Convert the stored value (always thousands) to the requested unit.
    """
    if unit not in {"thousands", "millions"}:
        raise ValueError("unit must be 'thousands' or 'millions'")

    cur = _ro_conn().cursor()
    cur.execute(
        """
        SELECT amount_thousands
        FROM obligations_amounts
        WHERE category_id=? AND year=?
        """,
        (category_id, year),
    )
    row = cur.fetchone()
    cur.connection.close()
    if row is None:
        raise ValueError(f"No data for category_id={category_id} in year {year}")

    amount_thousands = row[0]
    return amount_thousands if unit == "thousands" else amount_thousands / 1000.0


def convert_thousands_to_millions(amount_thousands: Union[int, float]) -> float:
    """Utility conversion helper."""
    return amount_thousands / 1000.0


def sum_amounts(amounts: List[Union[int, float]]) -> Union[int, float]:
    """Return the arithmetic sum of a list of numeric amounts."""
    return sum(amounts)

###############################################################################
# Supplementary & distractor tools – *not* needed for the correct solution     #
###############################################################################

def list_instruments() -> List[Dict[str, Union[int, str, float]]]:
    """A distractor helper: return a list of debt instruments (name, coupon, etc.)."""
    cur = _ro_conn().cursor()
    cur.execute(
        "SELECT instrument_id, instrument_name, coupon_rate FROM debt_instruments"
    )
    res = [
        {"instrument_id": r[0], "instrument_name": r[1], "coupon_rate": r[2]}
        for r in cur.fetchall()
    ]
    cur.connection.close()
    return res


def get_latest_quote_price(instrument_id: int) -> float:
    """Another distractor: fetch the latest (most recent) price quote for an instrument."""
    cur = _ro_conn().cursor()
    cur.execute(
        """
        SELECT price
        FROM instrument_quotes
        WHERE instrument_id=?
        ORDER BY quote_date DESC, id DESC
        LIMIT 1
        """,
        (instrument_id,),
    )
    row = cur.fetchone()
    cur.connection.close()
    if row is None:
        raise ValueError(f"No quotes found for instrument {instrument_id}")
    return row[0]
