import os
import sqlite3
from typing import List, Tuple, Dict

"""
A richer toolset for interacting with the *augmented* synthetic finance
SQLite database.  Every function below is intended to be callable by an
LLM-based agent through the smol-agents Tool interface.  No function
exposes raw SQL – each presents a small, human-friendly capability that,
when chained together, is sufficient (but not always *direct*) to answer
the target question.

Key points about the available abstractions:

1. The agent first has to identify the correct company.  `search_companies`
   lets it perform a fuzzy search over company names and tickers.
2. Once the company is known, it must discover what fiscal years have data
   via `list_fiscal_years`.
3. The agent then needs to learn which cash-flow line items exist for that
   company using `list_cash_flow_categories_for_company` (there are plenty
   of distractors).
4. Finally, the agent can query individual numeric figures through
   `get_cash_flow_amount`.

A handful of additional, *seemingly* attractive helpers are provided that
are irrelevant to the correct solution (e.g. `get_operating_cash_flow`).
They serve as potential distractions.
"""

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _connect():
    """Return a connection to the augmented SQLite database with FK support."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance DB not found at '{_DB_PATH}'. Did you run the "
            "database generator?"
        )
    conn = sqlite3.connect(_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

###############################################################################
# TOOL 1 – COMPANY DISCOVERY
###############################################################################

def search_companies(keyword: str) -> List[Tuple[str, str]]:
    """Search for companies whose *ticker* or *name* contains the given
    keyword (case-insensitive).

    Returns: a list of (ticker, full_name) tuples sorted alphabetically by
    ticker.  Example output:
        [
            ("SKWS", "Skyworks Solutions"),
            ("TSLA", "Tesla, Inc."),
        ]
    """
    kw = f"%{keyword.lower()}%"
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ticker, name
            FROM company
            WHERE lower(ticker) LIKE ? OR lower(name) LIKE ?
            ORDER BY ticker ASC;
            """,
            (kw, kw),
        )
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# TOOL 2 – WHAT FISCAL YEARS EXIST?
###############################################################################

def list_fiscal_years(ticker: str) -> List[int]:
    """Return an ascending list of fiscal years (e.g. 2008, 2009, …) for which
    the database stores *any* cash-flow information about the specified
    company.  Raises ValueError if the ticker does not exist.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM company WHERE ticker = ?;",
            (ticker.upper(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown company ticker '{ticker}'.")
        company_id = row[0]

        cur.execute(
            """
            SELECT DISTINCT fiscal_year
            FROM fiscal_year
            WHERE company_id = ?
            ORDER BY fiscal_year ASC;
            """,
            (company_id,),
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()

###############################################################################
# TOOL 3 – CATEGORY DISCOVERY FOR A COMPANY
###############################################################################

def list_cash_flow_categories_for_company(ticker: str) -> List[str]:
    """Return all distinct cash-flow line-item names (canonical form, lower-
    case) that appear for *any* fiscal year of the given company.  The list
    comes back in alphabetical order.  Handy for pattern matching.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM company WHERE ticker = ?;
            """,
            (ticker.upper(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown company ticker '{ticker}'.")
        company_id = row[0]

        cur.execute(
            """
            SELECT DISTINCT cfc.canonical_name
            FROM cash_flow_category cfc
            JOIN cash_flow_fact cf  ON cf.category_id   = cfc.id
            JOIN fiscal_year fy     ON cf.fiscal_year_id = fy.id
            WHERE fy.company_id = ?
            ORDER BY cfc.canonical_name ASC;
            """,
            (company_id,),
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()

###############################################################################
# TOOL 4 – THE MAIN NUMERIC FETCHER
###############################################################################

def get_cash_flow_amount(ticker: str, fiscal_year: int, category_name: str) -> int:
    """Return the *signed* cash-flow amount (in thousands of USD) for the
    given company/ticker, fiscal year and exact category name.  For example:

        get_cash_flow_amount("SKWS", 2010, "net cash used in investing activities")
        → -95329

    Raises ValueError if the (company, year, category) tuple does not exist.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM company WHERE ticker = ?;", (ticker.upper(),))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown company ticker '{ticker}'.")
        company_id = row[0]

        # Find fiscal_year row
        cur.execute(
            "SELECT id FROM fiscal_year WHERE company_id = ? AND fiscal_year = ?;",
            (company_id, fiscal_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No fiscal-year record for company '{ticker}' and year {fiscal_year}."
            )
        fy_id = row[0]

        cur.execute(
            "SELECT id FROM cash_flow_category WHERE canonical_name = ?;",
            (category_name.lower(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown cash-flow category '{category_name}'.")
        cat_id = row[0]

        cur.execute(
            """
            SELECT amount_thousands
            FROM cash_flow_fact
            WHERE fiscal_year_id = ? AND category_id = ?;
            """,
            (fy_id, cat_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cash-flow amount for ({ticker}, {fiscal_year}, '{category_name}')."
            )
        return row[0]
    finally:
        conn.close()

###############################################################################
# TOOL 5 – A DISTRACTOR (NOT NEEDED FOR CORRECT ANSWER)
###############################################################################

def get_operating_cash_flow(ticker: str, fiscal_year: int) -> int:
    """Convenience wrapper that returns the *operating* cash-flow figure for the
    given company and year, using the hard-coded category name
    'net cash provided by operating activities'.  Mostly a distraction.
    """
    return get_cash_flow_amount(
        ticker, fiscal_year, "net cash provided by operating activities"
    )

###############################################################################
# TOOL 6 – GENERIC HELPERS (POTENTIALLY USEFUL)
###############################################################################

def compute_absolute_percentage_change(new_value: int, old_value: int) -> float:
    """Compute the percentage change of the *absolute* magnitudes of two signed
    integers:  (|new| − |old|) / |old| × 100.  Returned value is a Python
    float.  This is exactly the metric required by the target question.
    """
    abs_new, abs_old = abs(new_value), abs(old_value)
    if abs_old == 0:
        raise ZeroDivisionError("Old value has zero magnitude; cannot compute change.")
    return (abs_new - abs_old) / abs_old * 100.0

###############################################################################
# List of public, agent-accessible callables ----------------------------------------------------
__all__ = [
    "search_companies",
    "list_fiscal_years",
    "list_cash_flow_categories_for_company",
    "get_cash_flow_amount",
    "get_operating_cash_flow",
    "compute_absolute_percentage_change",
]
