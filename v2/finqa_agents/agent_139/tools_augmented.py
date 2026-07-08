"""tools_augmented.py

Augmented toolset operating on the *normalised* synthetic_finance.db that is
produced by `synthetic_db_generator_augmented.py`.

Goals when designing this collection:
1. Expose fine-grained, *domain* concepts (companies, periods, metrics) so that
   an autonomous agent needs multiple hops to navigate from the high-level
   question to the atomic data points.
2. Keep every tool small and side-effect-free; they open the SQLite database,
   read, close – no persistent state on the Python side.
3. Provide a handful of extra (noise) tools that look plausible but are
   irrelevant to the target question – this raises the difficulty for agents
   that rely on superficial tool descriptions.

NOTE:  All numeric values stored in the DB already follow the units noted in
       each tool's docstring (e.g. revenue in MILLIONS of USD, EPS in USD per
       share).  The tools never perform implicit unit conversions.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple

DB_PATH = "synthetic_finance.db"

# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers (NOT exposed to the agent)                                   
# ─────────────────────────────────────────────────────────────────────────────

def _open_conn() -> sqlite3.Connection:  # pragma: no cover
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _fetch_value(query: str, params: Tuple) -> Optional[float]:
    """Utility: run a query expected to return a single *numeric* column."""
    conn = _open_conn()
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else float(row[0])
    finally:
        conn.close()


def _fetch_single_id(query: str, params: Tuple) -> Optional[int]:
    conn = _open_conn()
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else int(row[0])
    finally:
        conn.close()


def _fetch_list(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = _open_conn()
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


# ─────────────────────────────────────────────────────────────────────────────
#   Company-level utilities                                                     
# ─────────────────────────────────────────────────────────────────────────────

def find_company_id_by_ticker(ticker: str) -> int:
    """Return the *primary-key* of the company with the given stock‐ticker.

    Raises a ``ValueError`` if the ticker is not found.
    """
    cid = _fetch_single_id(
        "SELECT id FROM companies WHERE UPPER(ticker) = UPPER(?) LIMIT 1;", (ticker,)
    )
    if cid is None:
        raise ValueError(f"No company found with ticker '{ticker}'.")
    return cid


def search_company_ids_by_name(substring: str) -> List[int]:
    """Return **all** company-ids whose *name* contains the supplied substring
    (case-insensitive).  Helpful when the agent only knows the textual company
    name and not the ticker.
    """
    rows = _fetch_list(
        "SELECT id FROM companies WHERE LOWER(name) LIKE '%' || LOWER(?) || '%';",
        (substring,),
    )
    return [int(r[0]) for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
#   Reporting-period utilities                                                  
# ─────────────────────────────────────────────────────────────────────────────

def list_reporting_periods(company_id: int) -> List[str]:
    """Return a list of human-readable period names (e.g. "FY2008") for the
    specified company id.  The list is **not** sorted.
    """
    rows = _fetch_list(
        "SELECT period_name FROM reporting_periods WHERE company_id = ?;", (company_id,)
    )
    return [str(r[0]) for r in rows]


def get_period_id(company_id: int, fiscal_year: int) -> int:
    """Return the *reporting_periods* row-id for the full fiscal year supplied.
    Raises ``ValueError`` if no matching period exists.
    """
    pid = _fetch_single_id(
        """
        SELECT id
          FROM reporting_periods
         WHERE company_id = ? AND fiscal_year = ?
           AND period_name LIKE 'FY%'
         LIMIT 1;
        """,
        (company_id, fiscal_year),
    )
    if pid is None:
        raise ValueError(
            f"No FY period for company-id {company_id} in year {fiscal_year}"
        )
    return pid


# ─────────────────────────────────────────────────────────────────────────────
#   Metric-level utilities                                                      
# ─────────────────────────────────────────────────────────────────────────────

def get_metric_value(period_id: int, metric_code: str) -> float:
    """Fetch the numeric *value* for the given ``metric_code`` (e.g.
    "basic_earnings_per_share") in the selected reporting period.

    Raises ``ValueError`` if the fact is not found.
    """
    value = _fetch_value(
        """
        SELECT f.value
          FROM facts AS f
          JOIN metrics AS m ON m.id = f.metric_id
         WHERE f.period_id = ? AND m.code = ?
         LIMIT 1;
        """,
        (period_id, metric_code),
    )
    if value is None:
        raise ValueError(
            f"Metric '{metric_code}' not found for period-id {period_id}."
        )
    return value


# ─────────────────────────────────────────────────────────────────────────────
#   Financial calculations                                                      
# ─────────────────────────────────────────────────────────────────────────────

def calculate_shares_outstanding(income_millions: float, basic_eps: float) -> float:
    """Compute the weighted-average *basic* shares outstanding (in **millions**)
    using the canonical EPS formula – *and* round to one decimal place to
    mirror SEC filing presentation conventions.
    """
    if basic_eps == 0:
        raise ZeroDivisionError("Basic EPS cannot be zero.")
    return round(income_millions / basic_eps, 1)


# ─────────────────────────────────────────────────────────────────────────────
#   Composite helpers (fewer hops; still rely on primitives)                    
# ─────────────────────────────────────────────────────────────────────────────

def get_basic_shares_outstanding(company_ticker: str, fiscal_year: int) -> float:
    """High-level convenience wrapper that internally performs:
       1. company-lookup via ticker
       2. FY reporting-period lookup
       3. fetch *income from continuing ops* & *basic EPS*
       4. calculate & return shares outstanding (in millions)

    Retains the longer logical chain under-the-hood so that agents may still
    choose to replicate the journey step-by-step if they prefer.
    """
    cid = find_company_id_by_ticker(company_ticker)
    pid = get_period_id(cid, fiscal_year)

    income = get_metric_value(
        pid, "income_from_continuing_operations_available_to_common_stockholders"
    )
    eps = get_metric_value(pid, "basic_earnings_per_share")

    return calculate_shares_outstanding(income, eps)


# ─────────────────────────────────────────────────────────────────────────────
#   Distractor / non-essential tools                                            
# ─────────────────────────────────────────────────────────────────────────────

def get_revenue(company_ticker: str, fiscal_year: int) -> float:
    """Return *revenue* for the company / year.  Irrelevant to the asked
    question but perfectly valid financial data."""
    cid = find_company_id_by_ticker(company_ticker)
    pid = get_period_id(cid, fiscal_year)
    return get_metric_value(pid, "revenue")


def list_all_metric_codes() -> List[str]:
    """Return a list of EVERY metric code present in the DB – a high-entropy
    helper that can easily mislead an unstructured exploration policy."""
    rows = _fetch_list("SELECT code FROM metrics;")
    return [str(r[0]) for r in rows]


def get_random_noise_fact() -> Tuple[str, float]:
    """Return a *random* (metric_code, value) pair from a random company/year.
    Useful for debugging but entirely irrelevant to answering the EPS shares
    question.
    """
    rows = _fetch_list(
        """
        SELECT m.code, f.value
          FROM facts AS f
          JOIN metrics AS m ON m.id = f.metric_id
         ORDER BY RANDOM()
         LIMIT 1;
        """
    )
    if not rows:
        raise RuntimeError("No facts found in DB – database generation failed?")
    return rows[0]
