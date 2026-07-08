"""
tools_augmented.py
-------------------
A richer set of tools that interact with the *augmented* SQLite database
produced by `synthetic_db_generator_augmented.py`.

Design goals
============
1.  Keep a strict abstraction boundary: **no raw SQL** access for the agent.
2.  Force multi-hop reasoning.  The agent receives *pieces* of information and
    must combine them to compute the required percentage increase.
3.  Insert a few plausible but useless helpers to increase the search space and
    make the task more challenging for large language-model agents.
"""

from pathlib import Path
import sqlite3
from typing import Dict, List, Tuple, Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _one_row_one_col(query: str, params: Tuple) -> float:
    """Return a single scalar (expects exactly one row/one column)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for params={params}")
        return row[0]


def _all_rows(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Tools available to the agent
# ---------------------------------------------------------------------------

# Core (needed) tools --------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of fiscal years for which *any* financial metrics exist."""
    rows = _all_rows("SELECT DISTINCT year FROM financial_metrics ORDER BY year")
    return [int(r[0]) for r in rows]


def list_metrics_for_year(year: int) -> List[str]:
    """Return a list of metric names recorded for a given year (company-wide).

    Only rows with segment IS NULL (company total) are considered.
    """
    rows = _all_rows(
        """
        SELECT DISTINCT metric FROM financial_metrics
        WHERE year = ? AND segment IS NULL
        ORDER BY metric
        """,
        (year,),
    )
    return [str(r[0]) for r in rows]


def get_company_metric(year: int, metric_name: str) -> float:
    """Return the *company-wide* value of a metric for a given year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2017)
    metric_name : str
        The metric label, e.g. "interest_incurred", "capitalized_interest".
    """
    return float(
        _one_row_one_col(
            """
            SELECT value FROM financial_metrics
            WHERE year = ? AND metric = ? AND segment IS NULL
            """,
            (year, metric_name),
        )
    )


def get_interest_components(year: int) -> Dict[str, float]:
    """Return a dict with the two components required to compute interest expense.

    Keys present:
        - "interest_incurred"
        - "capitalized_interest"
    """
    return {
        "interest_incurred": get_company_metric(year, "interest_incurred"),
        "capitalized_interest": get_company_metric(year, "capitalized_interest"),
    }

# Distractor (irrelevant) tools ---------------------------------------------

def get_fx_rate(year: int, currency: str) -> float:
    """Return a fictitious average annual FX rate (currency per USD).

    Completely irrelevant for solving the target question.
    """
    return float(
        _one_row_one_col(
            "SELECT usd_rate FROM currency_rates WHERE year = ? AND currency = ?",
            (year, currency.upper()),
        )
    )


def get_note_description(note_id: int) -> str:
    """Return the description text from the financial statement note catalogue.

    This is a red-herring helper and does not aid in answering the main
    question, but it may attract an unwary agent.
    """
    return str(
        _one_row_one_col(
            "SELECT note_description FROM note_lookup WHERE note_id = ?",
            (note_id,),
        )
    )

# Public API -----------------------------------------------------------------
__all__ = [
    # Core tools
    "list_available_years",
    "list_metrics_for_year",
    "get_company_metric",
    "get_interest_components",
    # Distractors
    "get_fx_rate",
    "get_note_description",
]
