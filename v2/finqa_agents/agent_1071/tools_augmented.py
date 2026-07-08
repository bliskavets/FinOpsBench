import sqlite3
from typing import Dict, List, Optional

"""
A richer set of tool abstractions built on top of the *augmented* synthetic
finance database.  NO function below exposes raw SQL or the full contents of
any table.  Instead, carefully-designed helpers give an agent just enough
access to discover, traverse and retrieve the key data items—but only after a
few reasoning hops.

Every monetary value is returned in *millions of U.S. dollars* as a plain
Python ``float``.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NOT intended to be called by the agent directly)
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default location created by the generator


def _query_single_value(sql: str, params: tuple) -> Optional[float]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_company_id(ticker: str) -> Optional[int]:
    sql = "SELECT id FROM companies WHERE UPPER(ticker) = UPPER(?) LIMIT 1;"
    return _query_single_value(sql, (ticker,))


def _fetch_category_id(code: str) -> Optional[int]:
    sql = "SELECT id FROM categories WHERE UPPER(code) = UPPER(?) LIMIT 1;"
    return _query_single_value(sql, (code,))

# ---------------------------------------------------------------------------
# Public tool functions – these are exposed to the agent
# ---------------------------------------------------------------------------

def list_company_tickers() -> List[str]:
    """Return a list of *all* company tickers present in the database."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT ticker FROM companies ORDER BY ticker;")
    tickers = [row[0] for row in cur.fetchall()]
    conn.close()
    return tickers


def get_company_full_name(ticker: str) -> Optional[str]:
    """Given a ticker (case-insensitive) return the company’s full legal name.
    Returns ``None`` if the ticker does not exist.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM companies WHERE UPPER(ticker)=UPPER(?) LIMIT 1;",
        (ticker,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def list_metric_categories() -> List[str]:
    """Return a list of all *category codes* stored in the DB (e.g. “TOTAL_LONG_TERM_DEBT”)."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT code FROM categories ORDER BY code;")
    codes = [row[0] for row in cur.fetchall()]
    conn.close()
    return codes


def list_metrics_for_company_year(company_ticker: str, fiscal_year: int) -> Dict[str, float]:
    """Return a mapping *category_code → amount* for a given company & fiscal year.
    If the combination does not exist, an empty dict is returned.  Useful for
    discovering which metrics are available before fetching them individually.
    """
    cid = _fetch_company_id(company_ticker)
    if cid is None:
        return {}

    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.code, fm.amount_mm
        FROM   financial_metrics AS fm
        JOIN   categories        AS c ON c.id = fm.category_id
        WHERE  fm.company_id = ? AND fm.fiscal_year = ?;
        """,
        (cid, fiscal_year),
    )
    result = {code: amt for (code, amt) in cur.fetchall()}
    conn.close()
    return result


def get_metric_amount(company_ticker: str, category_code: str, fiscal_year: int) -> Optional[float]:
    """Retrieve the *amount* for a specific (company, category, year).

    Example::
        get_metric_amount("KMP", "TOTAL_LONG_TERM_DEBT", 2013)
    """
    cid = _fetch_company_id(company_ticker)
    cat_id = _fetch_category_id(category_code)
    if cid is None or cat_id is None:
        return None

    sql = (
        "SELECT amount_mm FROM financial_metrics "
        "WHERE company_id=? AND category_id=? AND fiscal_year=? LIMIT 1;"
    )
    return _query_single_value(sql, (cid, cat_id, fiscal_year))

# ---------------------------------------------------------------------------
# *Convenience* shortcuts – these wrap the generic helper above.  They make
# the agent’s life easier once it figures out the right category codes.
# ---------------------------------------------------------------------------


def get_total_long_term_debt(company_ticker: str, fiscal_year: int) -> Optional[float]:
    """Shortcut to obtain *Total long-term debt* for a company & year."""
    return get_metric_amount(company_ticker, "TOTAL_LONG_TERM_DEBT", fiscal_year)


def get_current_maturities_long_term_debt(company_ticker: str, fiscal_year: int) -> Optional[float]:
    """Shortcut to obtain *Current maturities of long-term debt* for a company & year."""
    return get_metric_amount(company_ticker, "CURRENT_MATURITIES_LTD", fiscal_year)

# ---------------------------------------------------------------------------
# A *decoy* function that looks relevant but will not help answer the target
# question.  Its presence increases the search space for less capable agents.
# ---------------------------------------------------------------------------

def get_total_outstanding_bond_principal(company_ticker: str) -> float:
    """Return the *sum* of principal amounts for **all** individual bond issues
    of a given company.  This metric is *NOT* the same as long-term debt on the
    balance sheet, but an uninformed agent may erroneously rely on it.
    """
    cid = _fetch_company_id(company_ticker)
    if cid is None:
        return 0.0

    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT IFNULL(SUM(principal_mm), 0.0) FROM debt_issues WHERE company_id=?;",
        (cid,),
    )
    total = cur.fetchone()[0]
    conn.close()
    return float(total)
