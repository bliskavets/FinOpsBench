import sqlite3
import os
import math
from typing import List, Dict, Tuple

"""
Augmented toolset layered on top of the augmented synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

Key design goals:
1.  No direct SQL access is exposed – only high-level, human-readable helper
    functions are provided.
2.  The information needed to answer the target question is reachable but
    requires multiple tool calls (≥2 hops):
        a. Locate the correct instrument id via `find_instrument_id_by_name`.
        b. Retrieve the yearly maturity values with `get_yearly_maturity`.
        c. Derive the delta via `calculate_difference`.
        d. Convert the delta/denominator pair into a percentage via
           `percentage_from_fraction`.
3.  Additional *distractor* tools expose information that is **not** required to
    solve the task (interest-rate data, hedging contracts, etc.) so that the
    agent must learn to ignore irrelevant paths.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    """Return a SQLite connection to the augmented synthetic database."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. Did you run the generator?"
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Core tools (useful for the question)
# ---------------------------------------------------------------------------

def find_instrument_id_by_name(keyword: str) -> List[Tuple[int, str, str]]:
    """Search instruments whose *name* contains the provided keyword (case-insensitive).

    Parameters
    ----------
    keyword : str
        A partial string to look for inside instrument names.

    Returns
    -------
    list of (instrument_id, name, category)
        All instruments that match the search criteria. Empty list if none.
    """
    conn = _get_connection()
    cur = conn.cursor()
    pattern = f"%{keyword.lower()}%"
    cur.execute(
        """
        SELECT instrument_id, name, category
        FROM instruments
        WHERE lower(name) LIKE ?
        """,
        (pattern,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_yearly_maturity(instrument_id: int, year: str) -> int:
    """Retrieve the maturity amount (in thousands USD) for the given instrument & year."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM maturities
        WHERE instrument_id = ? AND year = ?
        """,
        (instrument_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No maturity record found for instrument_id={instrument_id}, year='{year}'."
        )
    return row[0]


def calculate_difference(previous_value: int, current_value: int) -> int:
    """Return the arithmetic difference (current ‑ previous)."""
    return current_value - previous_value


def percentage_from_fraction(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Convert a *fraction* (numerator / denominator) into a percentage string.

    The result is *truncated* (towards zero) to the specified number of decimal
    places, not rounded, to mimic the behaviour seen in the original data.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must not be zero.")

    raw_pct = numerator / denominator * 100.0
    trunc_factor = 10 ** decimals
    truncated = math.trunc(raw_pct * trunc_factor) / trunc_factor
    fmt = f"{truncated:.{decimals}f}%" if decimals > 0 else f"{int(truncated)}%"
    return fmt

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (NOT needed for the answer)
# ---------------------------------------------------------------------------

def get_latest_interest_rate(instrument_id: int, rate_type: str = "fixed") -> float:
    """Return the most recent interest rate for the specified instrument & type."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rate
        FROM interest_rates
        WHERE instrument_id = ? AND rate_type = ?
        ORDER BY as_of DESC
        LIMIT 1
        """,
        (instrument_id, rate_type),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No interest rate found for the given parameters.")
    return row[0]


def list_hedging_counterparties(instrument_id: int) -> List[str]:
    """Return a list of counterparties involved in hedging contracts for the instrument."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT counterparty
        FROM hedging_contracts
        WHERE instrument_id = ?
        """,
        (instrument_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]