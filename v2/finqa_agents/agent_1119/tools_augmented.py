"""tools_augmented.py
A richer collection of helper functions ("tools") that operate on the *augmented*
`synthetic_finance.db` created in step-5.

Each function is intentionally *narrow* in scope so that an agent must chain
several of them together to reach the final answer.  Some extra utilities are
included to increase the action space and therefore the reasoning depth an
agent must explore.

All monetary values are stored in *millions of USD* exactly as they appear in
the scenario.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _open_db() -> sqlite3.Connection:
    """Open the SQLite database in **read-only** mode (defensive)."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tool functions — these will be surfaced to the agent.
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return an alphabetically-sorted list of all company names in the DB."""
    with _open_db() as conn:
        cur = conn.execute("SELECT name FROM companies ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]

def get_company_id(company_name: str) -> int:
    """Map a *company name* to its internal `company_id`.

    Raises:
        ValueError – if the company is not found.
    """
    with _open_db() as conn:
        cur = conn.execute("SELECT company_id FROM companies WHERE name = ?;", (company_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{company_name}' not found.")
    return int(row[0])

def list_metrics_for_company(company_id: int) -> List[str]:
    """List *distinct* financial metric names recorded for a given company."""
    query = (
        "SELECT DISTINCT fm.metric_name "
        "FROM financial_metrics fm "
        "JOIN yearly_financials yf ON yf.metric_id = fm.metric_id "
        "WHERE yf.company_id = ? "
        "ORDER BY fm.metric_name ASC;"
    )
    with _open_db() as conn:
        cur = conn.execute(query, (company_id,))
        return [row[0] for row in cur.fetchall()]

def get_metric_id(metric_name: str) -> int:
    """Return the internal `metric_id` for a given *metric name*."""
    with _open_db() as conn:
        cur = conn.execute(
            "SELECT metric_id FROM financial_metrics WHERE metric_name = ?;",
            (metric_name,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found.")
    return int(row[0])

def list_years_for_metric(company_id: int, metric_id: int) -> List[int]:
    """Return the fiscal years where data exists for `(company_id, metric_id)`."""
    query = (
        "SELECT year FROM yearly_financials "
        "WHERE company_id = ? AND metric_id = ? "
        "ORDER BY year ASC;"
    )
    with _open_db() as conn:
        cur = conn.execute(query, (company_id, metric_id))
        return [row[0] for row in cur.fetchall()]

def get_yearly_amount(company_id: int, metric_id: int, year: int) -> float:
    """Retrieve the *amount* for `(company_id, metric_id, year)`.

    Raises:
        ValueError – if the triplet is not present in the DB.
    """
    query = (
        "SELECT amount FROM yearly_financials "
        "WHERE company_id = ? AND metric_id = ? AND year = ?;"
    )
    with _open_db() as conn:
        cur = conn.execute(query, (company_id, metric_id, year))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data for company_id={company_id}, metric_id={metric_id}, year={year}."
        )
    return float(row[0])

def calculate_difference(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Utility to compute `new_value − old_value`, rounded to *decimals* places."""
    return round(new_value - old_value, decimals)

# ---------------------------------------------------------------------------
# Extra (potentially distracting) helper tools — an agent might call these but
# they are *not* essential for the canonical solution path.
# ---------------------------------------------------------------------------

def peek_random_financial_fact() -> str:
    """Return a random (company, metric, year, amount) tuple as a fun fact.

    This tool is **irrelevant** to the target question, but adds noise.
    """
    import random
    query = (
        "SELECT c.name, fm.metric_name, yf.year, yf.amount "
        "FROM yearly_financials yf "
        "JOIN companies c ON c.company_id = yf.company_id "
        "JOIN financial_metrics fm ON fm.metric_id = yf.metric_id "
        "ORDER BY RANDOM() LIMIT 1;"
    )
    with _open_db() as conn:
        cur = conn.execute(query)
        row = cur.fetchone()
    if not row:
        return "No data available."
    company, metric, year, amount = row
    return f"Did you know? In {year}, {company} reported {amount:.1f} million USD for {metric}."