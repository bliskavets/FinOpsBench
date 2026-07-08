import sqlite3
from typing import List, Optional

"""
A richer tool set that works on the *augmented* synthetic_finance.db.
-------------------------------------------------------------------
These helper functions purposefully expose only granular views on the data so
an agent needs to compose several calls (multi-hop reasoning) to arrive at the
final answer.

Database recap (see synthetic_db_generator_augmented.py):
    fiscal_years (fy_id, year, reporting_currency)
    liquidity_accounts (acct_id, fy_id, acct_type, amount_mn)
    income_statement_items (item_id, fy_id, category, subcategory, amount_mn)
    interest_rate_sensitivity (sens_id, fy_id, scenario, delta_interest_exp)

All amounts are stored in *millions of USD*.
"""

_DB_PATH = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _query(sql: str, params: tuple = (), db_path: str = _DB_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _query_single_value(sql: str, params: tuple = (), db_path: str = _DB_PATH) -> float:
    rows = _query(sql, params, db_path)
    if len(rows) == 0 or rows[0][0] is None:
        raise ValueError("Expected a single numeric value but found none.")
    if len(rows[0]) != 1:
        raise ValueError("Query returned more than one column; expected one.")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# Liquidity-related tools (cash & equivalents components)
# ---------------------------------------------------------------------------

def list_liquidity_account_types(year: int, *, db_path: Optional[str] = None) -> List[str]:
    """Return the distinct liquidity account types recorded for a fiscal year."""
    path = db_path or _DB_PATH
    sql = """
        SELECT DISTINCT la.acct_type
        FROM liquidity_accounts la
        JOIN fiscal_years fy ON fy.fy_id = la.fy_id
        WHERE fy.year = ?
        ORDER BY la.acct_type
    """
    rows = _query(sql, (year,), path)
    return [r[0] for r in rows]


def get_liquidity_amount(year: int, acct_type: str, *, db_path: Optional[str] = None) -> float:
    """Return the amount (mn USD) of a particular liquidity account type for the given year."""
    path = db_path or _DB_PATH
    sql = """
        SELECT la.amount_mn
        FROM liquidity_accounts la
        JOIN fiscal_years fy ON fy.fy_id = la.fy_id
        WHERE fy.year = ? AND la.acct_type = ?
    """
    return _query_single_value(sql, (year, acct_type), path)

# ---------------------------------------------------------------------------
# Income-statement tools
# ---------------------------------------------------------------------------

def list_income_statement_subcategories(year: int, category: str, *, db_path: Optional[str] = None) -> List[str]:
    """Return the distinct sub-categories within a category for the given year."""
    path = db_path or _DB_PATH
    sql = """
        SELECT DISTINCT isi.subcategory
        FROM income_statement_items isi
        JOIN fiscal_years fy ON fy.fy_id = isi.fy_id
        WHERE fy.year = ? AND isi.category = ?
        ORDER BY isi.subcategory
    """
    rows = _query(sql, (year, category), path)
    return [r[0] for r in rows]


def get_income_statement_amount(year: int, category: str, subcategory: str, *, db_path: Optional[str] = None) -> float:
    """Return the amount (mn USD) for a specific income-statement (sub)category."""
    path = db_path or _DB_PATH
    sql = """
        SELECT isi.amount_mn
        FROM income_statement_items isi
        JOIN fiscal_years fy ON fy.fy_id = isi.fy_id
        WHERE fy.year = ? AND isi.category = ? AND isi.subcategory = ?
    """
    return _query_single_value(sql, (year, category, subcategory), path)

# ---------------------------------------------------------------------------
# Interest-rate sensitivity (noise – may mislead an agent)
# ---------------------------------------------------------------------------

def get_interest_rate_sensitivity(year: int, scenario: str, *, db_path: Optional[str] = None) -> float:
    """Return the delta in interest expense for a rate scenario (pure distraction)."""
    path = db_path or _DB_PATH
    sql = """
        SELECT irs.delta_interest_exp
        FROM interest_rate_sensitivity irs
        JOIN fiscal_years fy ON fy.fy_id = irs.fy_id
        WHERE fy.year = ? AND irs.scenario = ?
    """
    return _query_single_value(sql, (year, scenario), path)

# ---------------------------------------------------------------------------
# Generic utility
# ---------------------------------------------------------------------------

def compute_percentage(numerator: float, denominator: float, *, decimals: int = 1) -> float:
    """Return numerator as a percentage of denominator rounded to `decimals`."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero")
    factor = 10 ** decimals
    return round((numerator / denominator) * 100.0, decimals)