import sqlite3
from typing import List, Dict, Optional

"""
Augmented Tools Layer
=====================
Abstractions the agent can rely on when working with the augmented
`synthetic_finance.db`.  No raw SQL exposure is given to the agent –
only high-level, purpose-driven helpers.

The underlying schema (see `synthetic_db_generator_augmented.py`) is
summarised here for reference *inside the code* (not visible to the
agent):

1. FiscalYear(id PK, year UNIQUE)
2. UnrecognizedTaxBenefit(id PK, fiscal_year_id FK, balance_type, amount_millions)
3. EffectiveTaxRateImpact(id PK, fiscal_year_id FK, impact_millions, description)
4. OtherFinancialMetric(id PK, fiscal_year_id FK, metric_name, amount_millions)

Only tables 1-3 are relevant for the correct solution; table 4 exists
solely to add noise.
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default location; can be overridden

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as public tools)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple, db_path: str) -> Optional[float]:
    """Execute *query* expecting a single numeric column in the first row.
    Returns the value as **float** or **None** if no row matched."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])


def _fetch_all(query: str, params: tuple, db_path: str) -> List[tuple]:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def list_available_fiscal_years(db_path: str = DB_PATH) -> List[int]:
    """Return all fiscal years that exist in the database (sorted)."""
    rows = _fetch_all("SELECT year FROM FiscalYear ORDER BY year;", tuple(), db_path)
    return [int(r[0]) for r in rows]


def get_fiscal_year_id(year: int, db_path: str = DB_PATH) -> int:
    """Return the *internal* ID that represents *year*.
    The ID is subsequently required by other specialised tools.
    Raises `ValueError` if the year is unknown."""
    val = _fetch_one("SELECT id FROM FiscalYear WHERE year = ?;", (year,), db_path)
    if val is None:
        raise ValueError(f"Fiscal year {year} not present in database.")
    return int(val)


def get_unrecognized_tax_benefit_balance(fiscal_year_id: int, balance_type: str = "ending", *, db_path: str = DB_PATH) -> float:
    """Return the *amount in millions* for the given *fiscal_year_id* and
    *balance_type* ("beginning" or "ending").
    Example usage (two-hop):
        fid = get_fiscal_year_id(2017)
        ending = get_unrecognized_tax_benefit_balance(fid, "ending")
    """
    balance_type = balance_type.lower().strip()
    if balance_type not in {"beginning", "ending"}:
        raise ValueError("balance_type must be 'beginning' or 'ending'.")
    val = _fetch_one(
        """
        SELECT amount_millions
        FROM UnrecognizedTaxBenefit
        WHERE fiscal_year_id = ? AND balance_type = ?;
        """,
        (fiscal_year_id, balance_type),
        db_path,
    )
    if val is None:
        raise ValueError(f"No {balance_type}-balance found for fiscal_year_id {fiscal_year_id}.")
    return val


def get_effective_tax_rate_impact(fiscal_year_id: int, db_path: str = DB_PATH) -> float:
    """Return the *impact_millions* stored in EffectiveTaxRateImpact for the
    provided *fiscal_year_id*.  This corresponds to the amount of
    unrecognised tax benefits that would have affected the effective tax
    rate if recognised.
    """
    val = _fetch_one(
        "SELECT impact_millions FROM EffectiveTaxRateImpact WHERE fiscal_year_id = ?;",
        (fiscal_year_id,),
        db_path,
    )
    if val is None:
        raise ValueError(f"No effective-rate impact entry for fiscal_year_id {fiscal_year_id}.")
    return val


def compute_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Utility to compute *part / whole × 100* and round to *decimals* places.
    Raises `ZeroDivisionError` when *whole* equals 0."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with zero denominator.")
    return round(part / whole * 100, decimals)

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (not needed to solve the task but possibly
# useful for other queries).
# ---------------------------------------------------------------------------

def get_beginning_balance(year: int, db_path: str = DB_PATH) -> float:
    """Return beginning balance (in millions) of unrecognised tax benefits for *year*."""
    fid = get_fiscal_year_id(year, db_path)
    return get_unrecognized_tax_benefit_balance(fid, "beginning", db_path=db_path)


def get_other_financial_metric(year: int, metric_name: str, db_path: str = DB_PATH) -> float:
    """Fetch an unrelated metric (pure noise). Example metric names include
    'cash_from_operations', 'interest_expense', etc."""
    metric_name = metric_name.strip().lower()
    val = _fetch_one(
        """
        SELECT amount_millions
        FROM OtherFinancialMetric
        WHERE fiscal_year_id = (SELECT id FROM FiscalYear WHERE year = ?)
              AND LOWER(metric_name) = ?;
        """,
        (year, metric_name),
        db_path,
    )
    if val is None:
        raise ValueError(f"Metric '{metric_name}' not found for year {year}.")
    return val
