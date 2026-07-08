"""tools_augmented.py – Extended utility layer for the augmented synthetic
finance database.

Each function exposed in the public API is intended to be used as a *tool* by
an autonomous agent.  All access to the underlying SQLite database happens via
these safe, read-only abstractions; the agent cannot issue arbitrary SQL.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Config & low-level helpers (PRIVATE – **NOT** exposed as tools)             #
###############################################################################

DB_PATH = Path("synthetic_finance.db")  # expected default location


def _open_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the finance database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at {DB_PATH.resolve()}. Run the "
            "synthetic_db_generator_augmented.py script first."
        )
    # Open in read-only mode so that an agent cannot mutate state
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _fetchall(query: str, params: Tuple = ()) -> list[tuple]:
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> tuple | None:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

###############################################################################
# Public tools                                                                #
###############################################################################

# --- Discovery helpers -------------------------------------------------------

def list_all_companies() -> List[str]:
    """Return alphabetically-sorted list with *exact* company names."""
    rows = _fetchall("SELECT name FROM companies ORDER BY name ASC")
    return [r[0] for r in rows]


def get_company_ticker(company_name: str) -> str:
    """Return the stock-ticker symbol of *company_name* (e.g. "DLPH")."""
    row = _fetchone(
        "SELECT ticker FROM companies WHERE name = ?", (company_name,)
    )
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in DB.")
    return row[0]


def get_company_sector(company_name: str) -> str:
    """Return the sector name for a given company (e.g. "Automotive")."""
    row = _fetchone(
        """
        SELECT s.sector_name
        FROM companies c
        JOIN sectors s ON s.id = c.sector_id
        WHERE c.name = ?
        """,
        (company_name,),
    )
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in DB.")
    return row[0]


def list_companies_by_sector(sector_name: str) -> List[str]:
    """Return all company names that belong to *sector_name*."""
    rows = _fetchall(
        """
        SELECT c.name
        FROM companies c
        JOIN sectors s ON s.id = c.sector_id
        WHERE s.sector_name = ?
        ORDER BY c.name ASC
        """,
        (sector_name,),
    )
    return [r[0] for r in rows]

# --- Price look-ups ----------------------------------------------------------

def list_price_dates(company_name: str) -> List[str]:
    """Return all dates (ISO YYYY-MM-DD) for which we have close prices."""
    rows = _fetchall(
        """
        SELECT cp.price_date
        FROM company_prices cp
        JOIN companies c ON c.id = cp.company_id
        WHERE c.name = ?
        ORDER BY cp.price_date ASC
        """,
        (company_name,),
    )
    return [r[0] for r in rows]


def get_company_close_price(company_name: str, iso_date: str) -> float:
    """Return the *close* price for *company_name* on *iso_date*."""
    row = _fetchone(
        """
        SELECT cp.close
        FROM company_prices cp
        JOIN companies c ON c.id = cp.company_id
        WHERE c.name = ? AND cp.price_date = ?
        """,
        (company_name, iso_date),
    )
    if row is None:
        raise ValueError(
            f"Price for '{company_name}' on date '{iso_date}' not found."
        )
    return row[0]


def get_first_recorded_close_price(company_name: str) -> Tuple[str, float]:
    """Return (date, close) for the *earliest* record we have of the company."""
    row = _fetchone(
        """
        SELECT cp.price_date, cp.close
        FROM company_prices cp
        JOIN companies c ON c.id = cp.company_id
        WHERE c.name = ?
        ORDER BY cp.price_date ASC
        LIMIT 1
        """,
        (company_name,),
    )
    if row is None:
        raise ValueError(f"No price records found for '{company_name}'.")
    return row  # tuple (date, close)


def get_last_recorded_close_price(company_name: str) -> Tuple[str, float]:
    """Return (date, close) for the *latest* record we have of the company."""
    row = _fetchone(
        """
        SELECT cp.price_date, cp.close
        FROM company_prices cp
        JOIN companies c ON c.id = cp.company_id
        WHERE c.name = ?
        ORDER BY cp.price_date DESC
        LIMIT 1
        """,
        (company_name,),
    )
    if row is None:
        raise ValueError(f"No price records found for '{company_name}'.")
    return row

# --- Market index helpers (not required for the ground-truth answer, but they
#     add breadth and potential distraction) ----------------------------------

def list_market_indexes() -> List[str]:
    """Return names of all market indexes stored in the DB."""
    rows = _fetchall("SELECT name FROM market_indexes ORDER BY name ASC")
    return [r[0] for r in rows]


def get_index_close_price(index_name: str, iso_date: str) -> float:
    """Return close level for *index_name* on *iso_date*."""
    row = _fetchone(
        """
        SELECT ip.close
        FROM index_prices ip
        JOIN market_indexes mi ON mi.id = ip.index_id
        WHERE mi.name = ? AND ip.price_date = ?
        """,
        (index_name, iso_date),
    )
    if row is None:
        raise ValueError(
            f"Index level for '{index_name}' on '{iso_date}' not found in DB."
        )
    return row[0]

# --- Simple arithmetic helper (non-DB) --------------------------------------

def compute_percentage_return(initial_value: float, final_value: float) -> float:
    """Utility function that computes (final-initial)/initial * 100."""
    if initial_value == 0:
        raise ValueError("Initial value is zero – cannot compute percentage return.")
    return (final_value - initial_value) / initial_value * 100.0

###############################################################################
# Exposed names for `from tools_augmented import *`                           #
###############################################################################

__all__ = [
    "list_all_companies",
    "get_company_ticker",
    "get_company_sector",
    "list_companies_by_sector",
    "list_price_dates",
    "get_company_close_price",
    "get_first_recorded_close_price",
    "get_last_recorded_close_price",
    "list_market_indexes",
    "get_index_close_price",
    "compute_percentage_return",
]
