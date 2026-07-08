import sqlite3
import os
from typing import List, Dict, Optional

"""
Augmented Tools for Synthetic Finance DB
---------------------------------------
These tools operate on the **augmented** synthetic_finance.db that was created
by `synthetic_db_generator_augmented.py`.

Design goals for the augmented toolkit
1.  Introduce an extra indirection layer (category description ➔ code ➔ fact
    table) so that a reasoning chain requires several steps.
2.  Provide a mix of helpful and distraction/decoy utilities.  Nothing here
    gives the final answer outright, but the correct solution remains
    attainable via a clear multi-hop path.

Key tables (for reference only – *not* exposed directly to an agent):
• category_codes(code, description)
• fx_impact_entries(year, category_code, direction, impact_million_usd, …)
• currency_rates(as_of_date, currency, usd_rate)  ← purely decorative
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _query_one(query: str, params: tuple):
    """Run a query expected to return a single row / single column value."""
    con = sqlite3.connect(_DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        con.close()


def _query_all(query: str, params: tuple = ()) -> List[tuple]:
    con = sqlite3.connect(_DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        con.close()

# ---------------------------------------------------------------------------
# Public-facing tool functions (exposed to the autonomous agent)
# ---------------------------------------------------------------------------

def list_available_financial_categories() -> List[str]:
    """
    Return a list of all **descriptions** (human-readable names) of financial
    categories found in the database.  Example result: ["Revenue", "Net earnings", …]
    """
    rows = _query_all("SELECT description FROM category_codes ORDER BY description ASC;")
    return [r[0] for r in rows]


def get_category_code_by_description(description: str) -> str:
    """
    Convert a human-readable *description* (e.g. "Revenue") into its canonical
    category *code* (e.g. "REV").  Raises ValueError if the mapping is not
    found.
    """
    code = _query_one(
        "SELECT code FROM category_codes WHERE LOWER(description) = LOWER(?) LIMIT 1;",
        (description.strip(),),
    )
    if code is None:
        raise ValueError(f"Unknown financial category description: {description}")
    return code


def get_fx_impact(year: int, category_code: str, direction: str = "unfavourable") -> int:
    """
    Fetch the foreign-currency impact **in USD millions** for a specific
    *year*, *category_code* (e.g. "REV"), and *direction* ("favourable" or
    "unfavourable").
    Example: get_fx_impact(2015, "REV", "unfavourable") ➔ 243
    """
    impact = _query_one(
        """
        SELECT impact_million_usd
        FROM fx_impact_entries
        WHERE year = ? AND category_code = ? AND direction = ?
        LIMIT 1;
        """,
        (year, category_code, direction.lower()),
    )
    if impact is None:
        raise ValueError(
            f"FX impact not found for year={year}, category={category_code}, direction={direction}."
        )
    return int(impact)


def compute_difference(value_a: int, value_b: int) -> int:
    """
    Return *value_a − value_b* as a convenience math helper.  Intended to be
    used, for instance, to derive an operating-expense impact as
            (revenue impact) − (net-earnings impact).
    """
    return value_a - value_b

# ---------------------------  DEC0Y / distraction tools  -------------------

def get_average_fx_rate(as_of_date: str, currency: str) -> Optional[float]:
    """
    Return the historical FX rate (units of the specified *currency* per 1 USD)
    for the given *as_of_date* (format YYYY-MM-DD).  NOTE: This information is
    **irrelevant** to the current task but could be useful in other contexts.
    """
    rate = _query_one(
        "SELECT usd_rate FROM currency_rates WHERE as_of_date = ? AND currency = ?;",
        (as_of_date, currency.upper()),
    )
    return None if rate is None else float(rate)


def convert_local_to_usd(amount_local: float, as_of_date: str, currency: str) -> Optional[float]:
    """
    Convert an *amount_local* denominated in a *currency* to USD using the
    stored FX rate for *as_of_date*.  Returns None if no rate is available.
    Intended purely as a decoy utility.
    """
    rate = get_average_fx_rate(as_of_date, currency)
    if rate is None:
        return None
    # usd_rate = units of currency per 1 USD ⇒ 1 unit local = 1 / usd_rate USD
    return amount_local / rate if rate != 0 else None
