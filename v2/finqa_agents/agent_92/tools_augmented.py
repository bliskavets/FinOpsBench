"""tools_augmented.py
A richer set of abstraction functions built on top of the augmented
SQLite database created by `synthetic_db_generator_augmented.py`.
The goal is to expose narrowly-scoped, human-readable tools that an
agent can compose to eventually compute the number of shares
outstanding for a fiscal year – while also providing plenty of
irrelevant distractions.

Only the functions themselves are intended to be visible to the agent.
Direct database access functions are kept private.
"""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal DB helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic database was not found. Run the DB generator first."
        )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    rows = _fetchall(query, params)
    return None if not rows else rows[0]


# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

# 1. Core retrieval tools ----------------------------------------------------

def get_income_statement_amount(year: int, line_item: str, presentation: str = "reported") -> float:
    """Return the amount (in millions) for a specific line item in the income
    statement for a given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2005).
    line_item : str
        Name of the line (case-insensitive), e.g. "Net Income".
    presentation : str, optional
        Either "reported" or "pro_forma". Defaults to "reported".
    """
    row = _fetchone(
        """
        SELECT amount_mil
        FROM income_statements
        WHERE year = ? AND LOWER(line_item) = LOWER(?) AND statement_typ = ?
        """,
        (year, line_item, presentation),
    )
    if row is None:
        raise ValueError(
            f"No income statement data for {line_item} ({presentation}) in {year}."
        )
    return float(row[0])


def get_eps_value(year: int, eps_type: str = "basic", presentation: str = "reported") -> float:
    """Return the EPS value for a given fiscal year.

    Parameters
    ----------
    year : int
    eps_type : str, optional
        "basic" or "diluted". Defaults to "basic".
    presentation : str, optional
        "reported" or "pro_forma". Defaults to "reported".
    """
    row = _fetchone(
        """
        SELECT eps_value
        FROM earnings_per_share
        WHERE year = ? AND eps_type = ? AND presentation = ?
        """,
        (year, eps_type, presentation),
    )
    if row is None:
        raise ValueError(f"No EPS data for {eps_type} ({presentation}) in {year}.")
    return float(row[0])


# 2. Computation helper ------------------------------------------------------

def calculate_weighted_avg_shares(net_income_mil: float, basic_eps: float) -> float:
    """Compute weighted-average shares outstanding (in millions).

    Rounds to one decimal place to match standard disclosure format.
    """
    if basic_eps == 0:
        raise ZeroDivisionError("EPS must not be zero.")
    return round(net_income_mil / basic_eps, 1)


# 3. Distractor / utility tools ---------------------------------------------


def list_available_years() -> List[int]:
    """Return all distinct fiscal years present in the DB (noise helper)."""
    rows = _fetchall("SELECT DISTINCT year FROM income_statements ORDER BY year")
    return [r[0] for r in rows]


def get_random_financial_fact(year: int) -> str:
    """Return a random line item and its amount for the given year.
    Purely for distraction; not deterministic."""
    rows = _fetchall(
        "SELECT line_item, amount_mil FROM income_statements WHERE year = ?", (year,)
    )
    if not rows:
        return "No data for that year."
    item, amt = random.choice(rows)
    return f"{item}: {amt} million USD"


def get_company_metadata(key: str) -> Optional[str]:
    """Fetch a metadata value (completely irrelevant to the task)."""
    row = _fetchone("SELECT value FROM metadata WHERE key = ?", (key,))
    return None if row is None else row[0]
