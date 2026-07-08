import os
import sqlite3
from typing import List, Optional, Tuple

"""
 tools_augmented.py
 ------------------
 A richer set of helper utilities that interact with the *augmented* synthetic
 database produced in *synthetic_db_generator_augmented.py*.

 1. Monetary values in the DB are stored in *thousands* of USD (kUSD).  Several
    convenience tools are provided to transform those figures into *millions*
    of USD (mUSD).
 2. The information the agent ultimately needs (short-term borrowings and total
    debt for 2019) is intentionally split over multiple calls so that solving
    the task requires a small reasoning chain rather than a single direct API
    call.
 3. A few additional / distracting tools are supplied (e.g. FX rates) that are
    irrelevant to the final answer but expand the action space.

 NOTE: An agent **must not** run raw SQL – every interaction with the database
 must go through the abstractions defined below.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

_DB_FILE = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Utility wrapper to execute a read-only query against the SQLite DB."""
    conn = sqlite3.connect(_DB_FILE)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core tools (useful for solving the task)
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return the fiscal years for which *any* debt entry exists."""
    rows = _run_query("SELECT DISTINCT year FROM debt_entries ORDER BY year;")
    return [int(r[0]) for r in rows]


def list_categories_for_year(year: int) -> List[str]:
    """List all debt category names that have an entry for the given *year*."""
    rows = _run_query(
        """
        SELECT c.name
        FROM debt_entries d
        JOIN categories c ON c.category_id = d.category_id
        WHERE d.year = ?
        ORDER BY c.name;
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_amount_kusd(year: int, category: str) -> int:
    """Return the amount (in *thousands* of USD) for *category* in *year*.

    Raises ValueError if the (year, category) pair cannot be found.
    """
    rows = _run_query(
        """
        SELECT d.amount_kusd
        FROM debt_entries d
        JOIN categories c ON c.category_id = d.category_id
        WHERE d.year = ? AND c.name = ?;
        """,
        (year, category),
    )
    if not rows:
        raise ValueError(f"No entry for year={year!r}, category={category!r}.")
    return int(rows[0][0])


def convert_kusd_to_musd(amount_kusd: int) -> float:
    """Convert a monetary amount from *thousands* of USD to *millions* of USD."""
    return amount_kusd / 1_000.0

# ---------------------------------------------------------------------------
# Convenience wrappers (optional but handy)
# ---------------------------------------------------------------------------

def get_debt_amount_musd(year: int, category: str) -> float:
    """Fetch debt amount for *category* / *year* directly in *millions* USD."""
    kusd = get_amount_kusd(year, category)
    return convert_kusd_to_musd(kusd)


def get_short_term_borrowings_musd(year: int) -> float:
    """Shortcut for «short-term borrowings» in millions USD."""
    return get_debt_amount_musd(year, "short-term borrowings")


def get_total_debt_musd(year: int) -> float:
    """Shortcut for «total debt» in millions USD."""
    return get_debt_amount_musd(year, "total debt")

# ---------------------------------------------------------------------------
# Distraction / ancillary tools (not necessary for the final answer)
# ---------------------------------------------------------------------------

def get_fx_rate(date: str, from_ccy: str = "USD", to_ccy: str = "EUR") -> float:
    """Return the spot FX rate for *date*. Purely decorative; never needed."""
    rows = _run_query(
        "SELECT rate FROM fx_rates WHERE fx_date = ? AND from_ccy = ? AND to_ccy = ?;",
        (date, from_ccy.upper(), to_ccy.upper()),
    )
    if not rows:
        raise ValueError("FX rate not found for given parameters.")
    return float(rows[0][0])


# ---------------------------------------------------------------------------
# Public symbol export (for «from tools_augmented import *»)
# ---------------------------------------------------------------------------

__all__ = [
    # Core task-relevant utilities
    "list_available_years",
    "list_categories_for_year",
    "get_amount_kusd",
    "convert_kusd_to_musd",
    "get_debt_amount_musd",
    "get_short_term_borrowings_musd",
    "get_total_debt_musd",
    # Extras / distractions
    "get_fx_rate",
]
