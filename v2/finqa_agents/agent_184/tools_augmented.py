import os
import sqlite3
from typing import List, Tuple, Optional

# Path to the SQLite DB created by `synthetic_db_generator_augmented.py`.
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper utilities (NOT exposed as tools) ---------------------------
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Optional[float]:
    """Run a query that is expected to return a single numeric cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a query that may return many rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools available to an agent ----------------------------------------
# ---------------------------------------------------------------------------

# --- Level-1: Basic data-access tools --------------------------------------

def get_gaap_cash_from_operations(year: int) -> float:
    """Return GAAP cash provided by operating activities for *year* (in M$)."""
    value = _fetch_one(
        "SELECT cash_from_operations FROM cash_flow_raw WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No GAAP cash-flow data for year {year}.")
    return value


def get_quarterly_securitization_amount(year: int, quarter: str) -> float:
    """Return the securitization-facility amount drawn in *quarter* of *year*.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2010).
    quarter : str
        One of "Q1", "Q2", "Q3", "Q4" (case-insensitive)."""

    quarter = quarter.upper()
    value = _fetch_one(
        "SELECT amount FROM receivables_securitization WHERE year = ? AND quarter = ?;",
        (year, quarter),
    )
    if value is None:
        raise ValueError(f"No securitization data for {quarter} {year}.")
    return value


def list_securitization_quarters(year: int) -> List[str]:
    """Return a list of quarters for which securitization data exists for *year*."""
    rows = _fetch_all(
        "SELECT quarter FROM receivables_securitization WHERE year = ? ORDER BY quarter;",
        (year,),
    )
    return [r[0] for r in rows]


# --- Level-2: Aggregation helpers ------------------------------------------

def get_total_securitization_amount(year: int) -> float:
    """Return the *total* securitization-facility amount for *year* (sum of quarters)."""
    total = _fetch_one(
        "SELECT SUM(amount) FROM receivables_securitization WHERE year = ?;", (year,)
    )
    if total is None:
        raise ValueError(f"No securitization data for year {year}.")
    return total


def compute_adjusted_cash_from_operations(year: int) -> float:
    """Compute GAAP operating cash *plus* securitization for *year* (in M$)."""
    gaap = get_gaap_cash_from_operations(year)
    secur = get_total_securitization_amount(year)
    return gaap + secur


# --- Generic math utilities -------------------------------------------------

def compute_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Return *part* as a percentage of *whole*, rounded to *decimals* places."""
    if whole == 0:
        raise ValueError("Denominator is zero; cannot compute percentage.")
    return round((part / whole) * 100, decimals)


# --- Distractor / non-essential tools --------------------------------------

def get_dividends_paid(year: int) -> Optional[float]:
    """Fetch dividends paid for *year* (noise data, may be None)."""
    return _fetch_one(
        "SELECT value FROM miscellany_metrics WHERE year = ? AND metric = 'dividends_paid';",
        (year,),
    )


def get_capex(year: int) -> Optional[float]:
    """Fetch capital-expenditure amount for *year* (noise data, may be None)."""
    return _fetch_one(
        "SELECT value FROM miscellany_metrics WHERE year = ? AND metric = 'capex';",
        (year,),
    )


def list_all_metrics(year: int) -> List[str]:
    """Return all metric names recorded in *miscellany_metrics* for *year*."""
    rows = _fetch_all(
        "SELECT metric FROM miscellany_metrics WHERE year = ? ORDER BY metric;", (year,)
    )
    return [r[0] for r in rows]
