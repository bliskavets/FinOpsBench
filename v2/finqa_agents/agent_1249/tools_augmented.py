"""tools_augmented.py
====================================================
A richer set of high-level tools that operate **on top** of
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.

The guiding principles when defining these tools are:
1.  Provide human-readable function names and doc-strings.  
2.  Never expose raw SQL to the agent; each tool is an abstraction that
    fulfils a *single* business-level need.  
3.  Keep the answer reachable, but in multiple hops.  
   *Example (intended path)*:                           
      ├─ get_primary_company_name()                     
      ├─ get_company_financial_amount()  [2014]         
      ├─ get_company_financial_amount()  [2013]         
      └─ calculate_ratio()                              
4.  Add non-essential “distractor” tools so that naïve agents might take
    sub-optimal paths.
"""
from __future__ import annotations

import random
import sqlite3
from pathlib import Path
from typing import Dict, List

# ---------------------------------------------------------------------------
# Internal helpers – *not* part of the public toolset
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _ensure_db_exists():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {_DB_PATH.resolve()}. You may need to run "
            "synthetic_db_generator_augmented.py first."
        )


def _fetch_all(query: str, params: tuple | list | None = None):
    _ensure_db_exists()
    conn = sqlite3.connect(str(_DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params or [])
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: tuple | list | None = None):
    rows = _fetch_all(query, params)
    if not rows:
        raise ValueError("No data returned from database for the given parameters.")
    return rows[0]


# ---------------------------------------------------------------------------
# MAIN TOOLS (Useful for answering the target question)
# ---------------------------------------------------------------------------

def get_primary_company_name() -> str:  # noqa: D401 – simple description
    """Return the *name* of the company that is flagged as the primary entity."""
    row = _fetch_one("SELECT name FROM companies WHERE is_primary = 1 LIMIT 1;")
    return row[0]


def list_financial_item_names(company_name: str) -> List[str]:
    """List all *distinct* financial item names reported by a given company."""
    rows = _fetch_all(
        """
        SELECT DISTINCT fi.name
        FROM company_financials cf
        JOIN companies c  ON c.id = cf.company_id
        JOIN financial_items fi ON fi.id = cf.item_id
        WHERE c.name = ?
        ORDER BY fi.name COLLATE NOCASE;
        """,
        (company_name,),
    )
    return [r[0] for r in rows]


def get_company_financial_amount(company_name: str, item_name: str, year: int) -> int:
    """Return the amount (in thousands USD) for *item_name* of *company_name* in *year*."""
    row = _fetch_one(
        """
        SELECT cf.amount
        FROM company_financials cf
        JOIN companies c  ON c.id = cf.company_id
        JOIN financial_items fi ON fi.id = cf.item_id
        WHERE c.name = ? AND fi.name = ? AND cf.year = ?
        LIMIT 1;
        """,
        (company_name, item_name, year),
    )
    return row[0]


def calculate_ratio(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator*, rounded to two decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing a ratio.")
    return round(numerator / denominator, 2)


# ---------------------------------------------------------------------------
# SUPPLEMENTARY / DISTRACTOR TOOLS
# (These are *not* needed for the optimal plan but add search complexity.)
# ---------------------------------------------------------------------------

def list_all_companies() -> List[str]:
    """Return an alphabetically sorted list of *all* company names in the database."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY name COLLATE NOCASE;")
    return [r[0] for r in rows]


def get_random_macro_indicator(year: int) -> Dict[str, int]:
    """Return a fake set of macro-economic indicators for the given year (noise)."""
    random.seed(year + 12345)  # deterministic for reproducibility
    return {
        "GDP_growth_basis_points": random.randint(-200, 500),
        "CPI_percent": round(random.uniform(0.5, 6.0), 1),
        "Unemployment_percent": round(random.uniform(3.0, 12.0), 1),
    }


def get_total_assets(company_name: str, year: int) -> int:
    """Return *Total Assets* for a company & year (not relevant to the target answer)."""
    try:
        return get_company_financial_amount(company_name, "Total Assets", year)
    except ValueError:
        raise ValueError(
            f"No Total Assets recorded for company '{company_name}' in year {year}."
        )


# Public re-export list specifying what is visible to the agent if tools are
# imported using: `from tools_augmented import *`
__all__ = [
    # Core useful tools
    "get_primary_company_name",
    "list_financial_item_names",
    "get_company_financial_amount",
    "calculate_ratio",
    # Distractors
    "list_all_companies",
    "get_random_macro_indicator",
    "get_total_assets",
]
