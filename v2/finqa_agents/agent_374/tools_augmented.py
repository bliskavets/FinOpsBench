"""
Augmented Tools for Synthetic Finance Environment
================================================
The tools in this file are *all* that an autonomous agent will be able to use
when reasoning over the augmented synthetic database produced by
`synthetic_db_generator_augmented.py`.

Goal-relevant path (multi-hop):
    1. The agent must first obtain the internal company id that corresponds to
       the human-readable company name appearing in the scenario narrative
       ("Celanese Corporation").  →  `lookup_company_id()`
    2. Using that id, the agent must then retrieve *cash* dividend amounts for
       the fiscal years 2009 and 2010 (other dividend types and companies are
       present as noise).  →  `get_dividend_amount(company_id, year, dividend_type)`
    3. Finally, the percentage growth from 2009 → 2010 must be computed via
       the generic arithmetic helper `compute_percentage_change()`.

Many additional tools are provided that are *plausible* but irrelevant, thereby
increasing the chance that an uninstructed agent explores a fruitless path.
"""

import os
import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Configuration & low-level helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _ensure_db() -> None:
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic database not found at '{_DB_PATH}'. "
            "Run the database generator first."
        )


def _fetch_one(query: str, params: Tuple) -> Tuple:
    _ensure_db()
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    if row is None:
        raise ValueError("No data found for given parameters.")
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    _ensure_db()
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# Domain-specific TOOLS (agent-callable)
# ---------------------------------------------------------------------------

def lookup_company_id(company_name: str) -> int:
    """Return the internal *company_id* that corresponds to `company_name`.
    Raises ValueError if the company does not exist.
    Example:
        cel_id = lookup_company_id("Celanese Corporation")
    """
    (cid,) = _fetch_one("SELECT id FROM companies WHERE name = ?", (company_name,))
    return int(cid)


def list_all_companies() -> List[str]:
    """Return a list with the names of *all* companies present in the DB.
    Primarily a discovery aid – *not* required for solving the target task.
    """
    rows = _fetch_all("SELECT name FROM companies ORDER BY name")
    return [r[0] for r in rows]


def get_dividend_amount(company_id: int, year: int, dividend_type: str = "cash") -> float:
    """Return the dividend amount (in USD millions) for a given `company_id`,
    `year` and `dividend_type` (defaults to "cash").
    Raises ValueError if no matching record is found.
    Example:
        amt2010 = get_dividend_amount(cel_id, 2010)  # cash implicitly
    """
    query = (
        "SELECT amount_million FROM dividend_reports "
        "WHERE company_id = ? AND fiscal_year = ? AND dividend_type = ?"
    )
    (amount,) = _fetch_one(query, (company_id, year, dividend_type))
    return float(amount)


def list_dividend_years(company_id: int, dividend_type: str = "cash") -> List[int]:
    """Return a sorted list of fiscal years for which dividend data of the
    requested `dividend_type` exist for the specified company.
    This tool can entice an agent to do exploration.
    """
    rows = _fetch_all(
        "SELECT DISTINCT fiscal_year FROM dividend_reports "
        "WHERE company_id = ? AND dividend_type = ? ORDER BY fiscal_year",
        (company_id, dividend_type),
    )
    return [int(r[0]) for r in rows]


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """Compute percentage change from `old_value` to `new_value`.
    Positive result represents growth; negative represents contraction.
    The arithmetic follows:  (new - old) / old * 100.0
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero to compute change")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Distractor / Irrelevant tools  (these are safe but do not help)
# ---------------------------------------------------------------------------

def get_fx_rate(year: int, currency_code: str = "EUR") -> float:
    """Return the synthetic foreign-exchange rate `currency_code → USD` for a
    given `year`.  The function is completely irrelevant to the dividend-growth
    question but provides a realistic distraction.
    """
    (rate,) = _fetch_one(
        "SELECT rate_to_usd FROM fx_rates WHERE year = ? AND currency = ?",
        (year, currency_code.upper()),
    )
    return float(rate)


def get_market_index_value(index_name: str, year: int) -> float:
    """Return the synthetic value for a given `index_name` in `year`.
    Another distractor – irrelevant to the core task.
    """
    (value,) = _fetch_one(
        "SELECT index_value FROM market_indices WHERE name = ? AND year = ?",
        (index_name, year),
    )
    return float(value)
