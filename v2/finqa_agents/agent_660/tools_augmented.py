"""tools_augmented.py
A richer collection of tools that sit on top of the augmented synthetic
SQLite database produced by *synthetic_db_generator_augmented.py*.

The helper/utility functions are **NOT** meant to be called directly by an
agent.  Only the public, documented functions that follow the naming
convention `snake_case` and contain a full docstring are considered tools.

Design choices for this augmented toolset:

1.  Several look-up tools purposefully expose _surrogate keys_ (company_id,
    year_id) that the fact table uses.  An agent can therefore choose
    among multiple pathways: either call the ready-made convenience tool
    that does the full JOIN in one step **or** perform a two-step journey
    (ticker ➜ company_id, calendar year ➜ year_id, then query fact table).
    The latter yields a longer reasoning chain that many models will try
    to exploit.

2.  Additional tools that surface *irrelevant* financial KPIs or the list
    of all available companies/years act as potential distractions.  They
    increase the action space and penalise shallow planning.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Return a *new* SQLite connection to the synthetic finance DB."""
    if db_path is None:
        db_path = _DB_PATH
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
#                             PUBLIC TOOL FUNCTIONS
# ---------------------------------------------------------------------------
# Only the functions below – each sporting a thorough docstring – are meant to
# be visible to an external agent.  Helper/utility routines sit above.
# ---------------------------------------------------------------------------

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# 1. Discovery tools
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

def list_all_company_tickers() -> List[str]:
    """Return every ticker symbol present in the database (sorted A→Z).

    Useful when the agent first wants to discover which companies exist
    before drilling into a particular one.
    """
    query = "SELECT ticker FROM dim_company ORDER BY ticker;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query)
        return [row[0] for row in cur.fetchall()]


def list_all_calendar_years() -> List[int]:
    """Return every calendar year for which any data exist (sorted desc)"""
    query = "SELECT calendar_year FROM dim_year ORDER BY calendar_year DESC;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query)
        return [int(r[0]) for r in cur.fetchall()]


# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# 2. ID look-up tools (can be chained to reach the fact table)
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

def get_company_id_from_ticker(ticker: str) -> int:
    """Resolve *ticker* (e.g. "GS") to the surrogate *company_id* key."""
    query = "SELECT company_id FROM dim_company WHERE ticker = ?;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (ticker.upper(),))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown ticker '{ticker}'.")
        return int(row[0])


def get_year_id_from_calendar_year(year: int) -> int:
    """Translate the human-readable *year* into the dim_year surrogate key."""
    query = "SELECT year_id FROM dim_year WHERE calendar_year = ?;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry for calendar year {year} in dim_year.")
        return int(row[0])


# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# 3. Fact-level tools (two variants: by IDs or by business keys)
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

def get_share_repurchase_millions_by_ids(company_id: int, year_id: int) -> float:
    """Return the *shares repurchased in millions* identified by keys.

    This low-level accessor works directly with surrogate keys.  When an
    agent chooses to call the two ID-look-up tools first, it will probably
    invoke this function next.
    """
    query = (
        "SELECT shares_mm FROM fact_share_repurchase "
        "WHERE company_id = ? AND year_id = ?;"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (company_id, year_id))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No repurchase data for company_id={company_id}, year_id={year_id}."
            )
        return float(row[0])


def get_share_repurchase_millions(ticker: str, year: int) -> float:
    """Convenience wrapper: *ticker* + *calendar year* ➜ shares repurchased.

    Internally this function resolves the surrogate keys and then delegates
    to `get_share_repurchase_millions_by_ids`.  It therefore offers a
    one-hop path for agents who prefer not to work with IDs explicitly.
    """
    company_id = get_company_id_from_ticker(ticker)
    year_id = get_year_id_from_calendar_year(year)
    return get_share_repurchase_millions_by_ids(company_id, year_id)


# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# 4. Additional (mostly distracting) tools
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

def list_available_metrics() -> List[str]:
    """Return the names of all financial metrics tracked in *dim_metric*."""
    query = "SELECT metric_name FROM dim_metric ORDER BY metric_name;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query)
        return [r[0] for r in cur.fetchall()]


def get_metric_value(ticker: str, year: int, metric_name: str) -> float:
    """Fetch a *random* financial KPI value – purely a distraction tool.

    The agent **does not** need to call this function to solve the target
    question.  Its presence enlarges the tool space and may lure weaker
    planning strategies into fruitless branches.
    """
    company_id = get_company_id_from_ticker(ticker)
    year_id = get_year_id_from_calendar_year(year)

    query_metric = "SELECT metric_id FROM dim_metric WHERE metric_name = ?;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query_metric, (metric_name,))
        m_row = cur.fetchone()
        if m_row is None:
            raise ValueError(f"Unknown metric '{metric_name}'.")
        metric_id = m_row[0]

        query_val = (
            "SELECT value FROM fact_fin_kpi "
            "WHERE company_id=? AND year_id=? AND metric_id=?;"
        )
        cur.execute(query_val, (company_id, year_id, metric_id))
        v_row = cur.fetchone()
        if v_row is None:
            raise ValueError("No KPI data for the specified combination.")
        return float(v_row[0])


# ---------------------------------------------------------------------------
# Convenience: expose what an import * would bring in
# ---------------------------------------------------------------------------
__all__ = [
    "list_all_company_tickers",
    "list_all_calendar_years",
    "get_company_id_from_ticker",
    "get_year_id_from_calendar_year",
    "get_share_repurchase_millions_by_ids",
    "get_share_repurchase_millions",
    "list_available_metrics",
    "get_metric_value",
]