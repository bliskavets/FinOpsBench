import sqlite3
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Tool Set – minimal, yet multi-step, abstraction layer over the database.
# ---------------------------------------------------------------------------
# The agent will have to:
#   1. Retrieve the signed cash‐flow figures for 2005 for two different
#      categories using get_cash_flow_amount().
#   2. Transform each signed value into an absolute magnitude with
#      absolute_value().  (The table keeps them negative because they are
#      “cash used”.)
#   3. Feed those magnitudes into compute_ratio() to obtain the requested
#      ratio rounded to two decimals.
# ---------------------------------------------------------------------------

def _query_db(year: int, category: str):
    """Internal helper – perform the SQL lookup and return a float amount."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' does not exist. Run the synthetic_db_generator first."
        )
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount FROM cash_flow
            WHERE year = ? AND category = ?
            """,
            (year, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cash-flow record found for year {year} and category '{category}'."
            )
        return float(row[0])
    finally:
        conn.close()


def get_cash_flow_amount(year: int, category: str) -> float:
    """
    Fetch the *signed* cash-flow amount (in millions of dollars) for a given
    year and cash-flow category.

    Parameters
    ----------
    year : int
        Calendar year – e.g., 2005.
    category : str
        Exact category name stored in the database, e.g.
        "cash used in investing activities".

    Returns
    -------
    float
        The numeric value (can be positive or negative).
    """
    return _query_db(year, category)


def absolute_value(value: float) -> float:
    """Return the absolute value of the provided number as float."""
    return abs(value)


def compute_ratio(numerator: float, denominator: float) -> float:
    """
    Compute `numerator / denominator` and round the result to two decimal
    places using standard HALF-UP rounding (e.g. 2.725 ⇒ 2.73).

    Both inputs must be non-zero; a ZeroDivisionError will be propagated
    otherwise.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – ratio undefined.")

    ratio = numerator / denominator
    rounded = float(Decimal(ratio).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    return rounded
