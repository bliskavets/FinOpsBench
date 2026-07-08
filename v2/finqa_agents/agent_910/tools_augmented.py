"""tools_augmented.py
A richer collection of *callable tools* that work with the **augmented**
SQLite database produced by `synthetic_db_generator_augmented.py`.

The schema is intentionally decomposed into several tables so that an agent
has to chain multiple tool calls to retrieve and compare the figures that are
relevant for the final answer.  Each public function below is therefore small
and single-purpose – the agent must compose them.

All helper functions accept an optional `db_path` argument so that unit tests
can point to a temporary file if desired.  By default the path is
`synthetic_finance.db`, which is what the generator script creates.
"""

from __future__ import annotations

import sqlite3
from typing import Optional, List

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal convenience wrapper (NOT exported as a tool)
# ---------------------------------------------------------------------------

def _scalar(query: str, params: tuple, db_path: str) -> Optional[float | int | str]:
    """Run *query* with *params* and return the first column of the first row.

    Returns None if the query yields no rows.
    """
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tool functions – these are what the external agent can call.
# ---------------------------------------------------------------------------

def find_company_id_by_symbol(symbol: str, db_path: str = DB_DEFAULT_PATH) -> Optional[int]:
    """Look up the internal *company_id* that corresponds to a ticker *symbol*."""
    return _scalar(
        "SELECT id FROM companies WHERE symbol = ?;",
        (symbol.upper(),),
        db_path,
    )


def get_period_id(company_id: int, fiscal_year: int, quarter: str, *, db_path: str = DB_DEFAULT_PATH) -> Optional[int]:
    """Return the *period_id* for the given (company, year, quarter) triple."""
    return _scalar(
        """
        SELECT id FROM fiscal_periods
        WHERE company_id = ? AND fiscal_year = ? AND quarter = ?;
        """,
        (company_id, fiscal_year, quarter),
        db_path,
    )


def fetch_high_price(period_id: int, db_path: str = DB_DEFAULT_PATH) -> Optional[float]:
    """Fetch the high share price associated with *period_id*."""
    return _scalar(
        "SELECT high_price FROM quarter_prices WHERE period_id = ?;",
        (period_id,),
        db_path,
    )


def fetch_low_price(period_id: int, db_path: str = DB_DEFAULT_PATH) -> Optional[float]:
    """Fetch the low share price – useful but **not** required for the target task (distractor)."""
    return _scalar(
        "SELECT low_price FROM quarter_prices WHERE period_id = ?;",
        (period_id,),
        db_path,
    )


def fetch_dividend(period_id: int, db_path: str = DB_DEFAULT_PATH) -> Optional[float]:
    """Return the per-share dividend for *period_id*."""
    return _scalar(
        "SELECT dividend FROM quarter_dividends WHERE period_id = ?;",
        (period_id,),
        db_path,
    )


def greater_than(value_a: float, value_b: float) -> bool:
    """Simple numerical comparison – returns *True* if *value_a* > *value_b*."""
    if value_a is None or value_b is None:
        raise ValueError("Inputs to greater_than() must not be NULL")
    return value_a > value_b


def boolean_and(cond_a: bool, cond_b: bool) -> bool:
    """Logical conjunction – returns True only if *both* arguments are True."""
    return cond_a and cond_b

# ---------------------------------------------------------------------------
# Additional *exploratory* helpers – potential red-herrings for an agent.
# ---------------------------------------------------------------------------

def list_all_company_symbols(db_path: str = DB_DEFAULT_PATH) -> List[str]:
    """Return a list of *all* ticker symbols present in the database.

    This is a deliberate distractor: the agent could waste calls inspecting
    irrelevant companies.
    """
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute("SELECT symbol FROM companies ORDER BY symbol ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
