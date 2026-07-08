"""tools_augmented.py
================================
A richer set of *tool* abstractions that sit on top of the **augmented**
SQLite database produced by ``synthetic_db_generator_augmented.py``.

The toolbox is intentionally larger than strictly necessary.  Only a subset of
these helpers is *actually* required to reach the final answer, while the rest
exist to enlarge the search space and lure naïve agents onto dead-ends.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Runtime configuration
# ---------------------------------------------------------------------------
# The test harness will set this environment variable so that tools know where
# the DB lives.  Fallback to the default filename.
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper: context-manager that opens/closes the connection safely.
# ---------------------------------------------------------------------------
class _Conn:
    def __enter__(self):
        self.conn = sqlite3.connect(DB_PATH)
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.conn.close()
        # propagate exceptions if any
        return False


# ---------------------------------------------------------------------------
# Low-level primitives (mostly internal)
# ---------------------------------------------------------------------------

def _fetch_company_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM companies WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company named '{name}' not found in database")
    return row[0]


def _fetch_metric(cur: sqlite3.Cursor, company_id: int, year: int, metric: str) -> float:
    cur.execute(
        """
        SELECT value_million
        FROM   financial_metrics
        WHERE  company_id = ? AND fiscal_year = ? AND metric = ?;
        """,
        (company_id, year, metric),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Metric '{metric}' for company_id={company_id} in {year} not found"
        )
    return row[0]


# ---------------------------------------------------------------------------
# Public tool surface
# ---------------------------------------------------------------------------

def search_companies(keyword: str) -> List[str]:
    """
    Return **all** company names whose name *contains* the supplied *keyword*
    (case-insensitive substring match).  The order of results is the natural
    SQLite order (rowid ascending).
    """
    kw_lc = f"%{keyword.lower()}%"
    with _Conn() as conn:
        cur = conn.execute(
            "SELECT name FROM companies WHERE lower(name) LIKE ?;", (kw_lc,)
        )
        return [row[0] for row in cur.fetchall()]


def get_net_revenue(company_name: str, year: int) -> float:
    """
    Return *net revenue* for the specified company and year (in **millions USD**).
    """
    with _Conn() as conn:
        cur = conn.cursor()
        cid = _fetch_company_id(cur, company_name)
        return _fetch_metric(cur, cid, year, "net_revenue")


def get_net_income(company_name: str, year: int) -> float:
    """
    Return *net income* for the specified company and year (in **millions USD**).
    """
    with _Conn() as conn:
        cur = conn.cursor()
        cid = _fetch_company_id(cur, company_name)
        return _fetch_metric(cur, cid, year, "net_income")


# ---------------------------------------------------------------------------
# Generic math helpers – encourage multi-hop reasoning
# ---------------------------------------------------------------------------

def calc_difference(value_later: float, value_earlier: float) -> float:
    """
    Compute the simple arithmetic difference ``value_later - value_earlier``.
    The name avoids leaking any financial semantics – it's just math.
    """
    return value_later - value_earlier


def calc_sum(a: float, b: float) -> float:
    """Return ``a + b``.  Provided to force an agent to use a tool for addition."""
    return a + b


# ---------------------------------------------------------------------------
# Distractor tools (not needed for the solution)
# ---------------------------------------------------------------------------

def get_ebitda(company_name: str, year: int) -> float:
    """Return EBITDA for the company/year if present; raises if absent."""
    with _Conn() as conn:
        cur = conn.cursor()
        cid = _fetch_company_id(cur, company_name)
        return _fetch_metric(cur, cid, year, "ebitda")


def list_available_metrics(company_name: str) -> List[str]:
    """
    Return every *metric* recorded in the DB for *company_name* (deduplicated).
    Purely informational; not required for the main task.
    """
    with _Conn() as conn:
        cur = conn.cursor()
        cid = _fetch_company_id(cur, company_name)
        cur.execute(
            "SELECT DISTINCT metric FROM financial_metrics WHERE company_id = ?;",
            (cid,),
        )
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Explicit re-export list – required by smol-agents runtime
# ---------------------------------------------------------------------------
__all__ = [
    # Core search & retrieval
    "search_companies",
    "get_net_revenue",
    "get_net_income",
    # Maths helpers
    "calc_difference",
    "calc_sum",
    # Distractions
    "get_ebitda",
    "list_available_metrics",
]