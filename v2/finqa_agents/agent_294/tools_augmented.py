"""tools_augmented.py
A richer toolset that interfaces with the augmented synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.
Each callable function below can be exposed to an LLM as a tool.

NOTE:  The agent **must** chain a few of the tools to reach the final
answer.  There is deliberately *no* single tool that jumps straight from
question to answer.
"""

import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Configuration                                                               
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default location of the generated db


# ---------------------------------------------------------------------------
# Internal helper utilities (NOT exposed directly to the agent)               
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()):
    """Run a SELECT that is expected to return a single scalar value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def _get_valuation_method_id(method_code: str) -> int:
    """Translate a human-friendly valuation-method code (e.g. 'LIFO') into
    its surrogate key in the database."""
    vid = _fetch_one(
        "SELECT id FROM valuation_methods WHERE UPPER(method_code) = UPPER(?) LIMIT 1;",
        (method_code,),
    )
    if vid is None:
        raise ValueError(f"Unknown valuation method code: {method_code}")
    return vid


# ---------------------------------------------------------------------------
# Public tools                                                                
# Each function is intentionally narrow so that an agent needs multiple hops 
# to combine them into a final solution.                                      
# ---------------------------------------------------------------------------

def list_available_fiscal_years() -> List[int]:
    """Return an ordered list of fiscal years present in the inventory data."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT fiscal_year
            FROM fiscal_periods
            ORDER BY fiscal_year;
            """
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_period_id_for_year(fiscal_year: int) -> int:
    """Return the primary-key identifier for the full-year fiscal period that
    ended in *fiscal_year*.  Raises if no such period exists."""
    pid = _fetch_one(
        """
        SELECT id
        FROM fiscal_periods
        WHERE fiscal_year = ? AND period_type = 'FY'
        LIMIT 1;
        """,
        (fiscal_year,),
    )
    if pid is None:
        raise ValueError(f"No FY period found for year {fiscal_year}.")
    return pid


def get_period_end_date(period_id: int) -> str:
    """Return the calendar date (ISO string) on which the given fiscal period
    ended."""
    date_str = _fetch_one(
        "SELECT period_end FROM fiscal_periods WHERE id = ? LIMIT 1;", (period_id,)
    )
    if date_str is None:
        raise ValueError(f"Fiscal-period id {period_id} not found.")
    return date_str


def get_inventory_amount(
    period_id: int,
    valuation_method_code: str,
    gross_or_net: str = "NET",
) -> int:
    """Return the inventory *amount* (in THOUSANDS of USD) stored for a given
    fiscal-period id, valuation method (e.g. 'LIFO'), and category ('NET' or
    'GROSS').  This mirrors the schema in the augmented DB.
    """
    vm_id = _get_valuation_method_id(valuation_method_code)

    # We purposefully do **not** convert units – the data are already stored in
    # thousands of USD, exactly as disclosed in the original footnote.
    amount = _fetch_one(
        """
        SELECT amount
        FROM inventory_snapshots
        WHERE fiscal_period_id = ?
          AND valuation_method_id = ?
          AND UPPER(gross_or_net) = UPPER(?)
        LIMIT 1;
        """,
        (period_id, vm_id, gross_or_net),
    )
    if amount is None:
        raise ValueError(
            f"No inventory snapshot for period_id={period_id}, method={valuation_method_code}, net/gross={gross_or_net}."
        )
    return amount


def calculate_difference(start_value: int, end_value: int) -> int:
    """Return *end_value − start_value*.  A positive result means an increase
    occurred over the period, negative implies a decrease."""
    return end_value - start_value


def cfo_effect_from_inventory_change(change_thousands: int) -> int:
    """Translate a change in inventory (in thousands USD) into its effect on
    Cash Flow from Operations (CFO) per working-capital conventions.  An
    inventory *increase* (positive change) is a *use* of cash and therefore
    *reduces* CFO (negative sign).  Conversely, a decrease is a source of cash.
    """
    return -change_thousands

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (they look useful but aren’t required)     
# ---------------------------------------------------------------------------

def get_currency_description(code: str) -> Optional[str]:
    """Return the textual description of a currency code (e.g. 'USD → U.S. Dollars')."""
    return _fetch_one(
        "SELECT description FROM currencies WHERE UPPER(code) = UPPER(?) LIMIT 1;",
        (code,),
    )


def list_valuation_methods() -> List[str]:
    """Return a list of all valuation-method codes available in the DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT method_code FROM valuation_methods ORDER BY method_code;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
