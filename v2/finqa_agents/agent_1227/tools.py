import sqlite3
from typing import Optional

# Default location of the SQLite database that synthetic_db_generator.py
# creates. If you place the DB elsewhere, override DB_PATH when
# importing or call the helpers with the db_path kw-argument.
DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: tuple, db_path: str) -> Optional[float]:
    """Internal helper to execute a query that should return exactly one
    numeric value. Returns the value as a float or None if no row exists.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])


# -----------------------------------------------------------------------
# Public tools that an agent can call
# -----------------------------------------------------------------------

def get_unrecognized_tax_benefit_ending_balance(year: int, db_path: str = DB_PATH) -> float:
    """Return the ending balance (in millions) of unrecognized tax
    benefits for the specified fiscal *year*.
    Example: get_unrecognized_tax_benefit_ending_balance(2017) → 61.5
    """
    value = _fetch_one(
        "SELECT ending_balance_millions FROM UnrecognizedTaxBenefits WHERE year = ?;",
        (year,),
        db_path,
    )
    if value is None:
        raise ValueError(f"No ending balance recorded for year {year}.")
    return value


def get_amount_affecting_effective_tax_rate(year: int, db_path: str = DB_PATH) -> float:
    """Return the amount (in millions) of unrecognized tax benefits that,
    if recognised, would have affected the effective tax rate for the
    specified fiscal *year*.
    Example: get_amount_affecting_effective_tax_rate(2017) → 47.1
    """
    value = _fetch_one(
        "SELECT amount_millions FROM EffectiveTaxRateRelatedAmount WHERE year = ?;",
        (year,),
        db_path,
    )
    if value is None:
        raise ValueError(f"No effective-rate amount recorded for year {year}.")
    return value


def compute_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Compute *part / whole × 100* and round to *decimals* decimal places.
    Raises ZeroDivisionError when *whole* is zero.
    Example: compute_percentage(47.1, 61.5, 1) → 76.6
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage.")
    return round(part / whole * 100, decimals)
