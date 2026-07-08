import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Dict, List, Tuple

DB_PATH = Path("synthetic_finance.db")

#######################################################################
# Low-level helpers ( NOT exposed to the agent )
#######################################################################

def _query_single_amount(year: int, category_keyword: str) -> float:
    """Internal helper that returns a single numeric amount from the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM statutory_surplus
        WHERE year = ? AND lower(category) LIKE '%' || lower(?) || '%'
        """,
        (year, category_keyword),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No amount found for year={year} and keyword='{category_keyword}'.")
    return float(row[0])

#######################################################################
# Public tools ( These will be registered with the agent )
#######################################################################

def fetch_surplus_amount(year: int, category_keyword: str) -> float:
    """Return the statutory surplus amount (in millions USD) for a given year and category keyword.

    Args:
        year: calendar year of interest (e.g., 2014).
        category_keyword: case-insensitive keyword that must appear in the category label
                          stored in the database.  Examples: "property and casualty",
                          "total", "life insurance".

    Returns:
        The numeric statutory surplus amount.
    """
    return _query_single_amount(year, category_keyword)

def list_categories_for_year(year: int) -> List[str]:
    """Return every category label available for the specified year."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT category FROM statutory_surplus WHERE year = ? ORDER BY category",
        (year,),
    )
    cats = [row[0] for row in cur.fetchall()]
    conn.close()
    return cats

def calculate_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Return `part/whole` as a percentage string rounded to the given precision.

    Example: calculate_percentage(8069, 15226, 1) -> "53.0%"
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` argument must be non-zero.")
    pct = Decimal(part) / Decimal(whole) * 100
    quant = '1' if precision == 0 else '0.' + '0' * (precision - 1) + '1'
    pct = pct.quantize(Decimal(quant), rounding=ROUND_HALF_UP)
    return f"{pct}%"