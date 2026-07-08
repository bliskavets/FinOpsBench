"""tools.py

A curated set of helper functions ("tools") that expose *only* the business
logic needed to answer questions about Entergy's generating-station
capabilities.  The tools intentionally hide the raw SQL layer so an agent must
compose calls to these abstractions in order to reason about the data.

All tools connect to the SQLite database produced by ``synthetic_db_generator.
py`` (default file name: ``synthetic_finance.db``).
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools) ------------------------------------
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_db(query: str, params: Tuple | None = None):
    """Execute *read-only* SQL on the finance DB and return all rows."""
    params = params or ()
    with sqlite3.connect(_DB_PATH) as conn:
        cursor = conn.execute(query, params)
        return cursor.fetchall()

# ---------------------------------------------------------------------------
# Public Tooling API ---------------------------------------------------------
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list of all company names present in the capability table."""
    rows = _query_db("SELECT company FROM company_capability ORDER BY company")
    return [r[0] for r in rows]


def get_company_total_capability(company: str) -> float:
    """Return the *total* generating capability (in MW) for the given company."""
    rows = _query_db(
        "SELECT total_capability_mw FROM company_capability WHERE company = ?", (company,)
    )
    if not rows:
        raise ValueError(f"Unknown company: {company}")
    return float(rows[0][0])


def get_company_nuclear_capability(company: str) -> float:
    """Return the *nuclear* generating capability (in MW) for the given company."""
    rows = _query_db(
        "SELECT nuclear_capability_mw FROM company_capability WHERE company = ?", (company,)
    )
    if not rows:
        raise ValueError(f"Unknown company: {company}")
    return float(rows[0][0])


def calculate_percentage(numerator: float, denominator: float) -> str:
    """Utility tool to convert a ratio into a percentage string with one decimal.

    Example: ``calculate_percentage(50, 200)`` -> ``"25.0%"``
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation is 0")
    pct = (numerator / denominator) * 100.0
    return f"{pct:.1f}%"