"""tools_augmented.py

An expanded toolset built atop the **augmented** synthetic finance database.  
Each public function below is a *tool* that a language-model agent can invoke.  
The design purposefully splits the retrieval workflow into multiple hops so
that answering even a seemingly simple question (such as computing Teleflex’s
2013-to-2014 ROI) requires chaining several calls.

Key ideas
==========
1. Company resolution requires going from a *name/alias* → *company_id*.
2. Financial figures are retrieved by **company_id** only (no direct name
   access), forcing the resolution hop.
3. Generic math / formatting helpers are provided so the agent does not need
   to implement arithmetic in-prompt.
4. Additional, totally unnecessary (but realistic-looking) tools are exposed
   to increase the search space and tempt an unwary agent down the wrong path.
   These do *not* help to answer the ROI question.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers & constants (NOT part of the exposed tool API)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _run_query(sql: str, params: Tuple) -> List[Tuple]:
    """Execute *sql* with *params* and return all resulting rows."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic DB not found at {_DB_PATH.resolve()}. Run the generator first."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row  # column-name access if desired
        cur = conn.execute(sql, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions (agent-callable)
# ---------------------------------------------------------------------------

def resolve_company_identifier(name_or_alias: str) -> Optional[int]:
    """Return the *company_id* that corresponds to *name_or_alias*.

    The search is case-insensitive and checks both the canonical company
    name as well as any aliases registered in *company_alias*.
    Returns the integer *company_id* or *None* if no match is found.
    """
    # Try canonical name first.
    rows = _run_query(
        "SELECT id FROM companies WHERE lower(name) = lower(?)",
        (name_or_alias,),
    )
    if rows:
        return rows[0]["id"]

    # Fallback to alias table.
    rows = _run_query(
        "SELECT company_id FROM company_alias WHERE lower(alias) = lower(?)",
        (name_or_alias,),
    )
    if rows:
        return rows[0]["company_id"]

    return None


def get_cumulative_value(company_id: int, year: int) -> Optional[float]:
    """Fetch the cumulative *index_value* for *company_id* in *year*.

    This is analogous to a base-100 total-return series.  Returns *None* if the
    row does not exist.
    """
    rows = _run_query(
        "SELECT index_value FROM stock_performance WHERE company_id = ? AND year = ?",
        (company_id, year),
    )
    return rows[0]["index_value"] if rows else None


def compute_percentage_change(start_value: float, end_value: float) -> float:
    """Compute ((end − start) / start) × 100 as a plain percentage."""
    if start_value == 0:
        raise ValueError("start_value cannot be zero when computing percent change")
    return (end_value - start_value) / start_value * 100.0


def format_as_percentage(value: float, decimals: int = 0) -> str:
    """Return *value* formatted as a percentage string (e.g., "24%" or "24.17%")."""
    if decimals == 0:
        value = round(value)
        return f"{int(value)}%"
    return f"{value:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Distractor / non-essential tools
# ---------------------------------------------------------------------------

def list_companies_in_sector(sector: str) -> List[str]:
    """Return alphabetical list of all company *names* that belong to *sector*."""
    rows = _run_query(
        "SELECT name FROM companies WHERE lower(sector) = lower(?) ORDER BY name ASC",
        (sector,),
    )
    return [r["name"] for r in rows]


def get_dividend_per_share(company_id: int, year: int) -> Optional[float]:
    """Retrieve the recorded *dividend_per_share* for the given company/year.

    This information is entirely *irrelevant* for the ROI question but may look
    enticing to an agent.
    """
    rows = _run_query(
        "SELECT dividend_per_share FROM dividends WHERE company_id = ? AND year = ?",
        (company_id, year),
    )
    return rows[0]["dividend_per_share"] if rows else None
