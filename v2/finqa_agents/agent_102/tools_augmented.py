"""tools_augmented.py

Higher-level helper utilities that an LLM agent can invoke while working on the
*augmented* finance-disclosure database produced by
``synthetic_db_generator_augmented.py``.  The schema is deliberately more
normalized than before, therefore the path to the data now spans several hops
(table joins).  The tools are designed so that an agent has to call at least
three different functions to reach the core numeric values that are required
for the final answer.

IMPORTANT
---------
Raw SQL access is *not* exposed.  Each function represents a single, concise
business action.  Some additional "distractor" utilities are offered; they are
fully functional but **not** necessary for solving the question.  Their only
purpose is to increase the branching factor of the search space.
"""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

_DB_PATH = Path("synthetic_finance.db")
###############################################################################
# Internal helpers                                                            #
###############################################################################


def _ensure_db_exists() -> None:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file not found. Did you run synthetic_db_generator_augmented.py?"
        )


def _fetch_one(query: str, params: Tuple[Any, ...]) -> Optional[Tuple]:
    _ensure_db_exists()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple[Any, ...]) -> List[Tuple]:
    _ensure_db_exists()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# Core task-relevant tools                                                    #
###############################################################################


def fetch_fiscal_year_id(year: int) -> int:
    """Return the primary-key *year_id* for the supplied calendar *year*."""
    row = _fetch_one(
        "SELECT year_id FROM fiscal_years WHERE year = ?;", (year,)
    )
    if row is None:
        raise ValueError(f"Year {year} not found in database.")
    return int(row[0])


def fetch_obligation_category_id(category_name: str) -> int:
    """Return the primary-key *category_id* for the supplied *category_name*."""
    row = _fetch_one(
        "SELECT category_id FROM obligation_categories WHERE lower(name) = lower(?);",
        (category_name,),
    )
    if row is None:
        raise ValueError(f"Category '{category_name}' not found in database.")
    return int(row[0])


def fetch_obligation_amount(year_id: int, category_id: int) -> float:
    """Return *amount_million* (in millions USD) for (year_id, category_id)."""
    row = _fetch_one(
        """
        SELECT amount_million
        FROM contractual_obligations
        WHERE year_id = ? AND category_id = ?;
        """,
        (year_id, category_id),
    )
    if row is None:
        raise ValueError(
            f"No obligation amount found for year_id={year_id}, category_id={category_id}."
        )
    return float(row[0])


def compute_percentage_increase(old_amount: float, new_amount: float) -> float:
    """Compute percentage increase from *old_amount* to *new_amount*."""
    if old_amount == 0:
        raise ZeroDivisionError("Old amount is zero – cannot compute percentage increase.")
    return (new_amount - old_amount) / old_amount * 100.0

###############################################################################
# Supplementary / distractor tools                                           #
###############################################################################


def list_obligation_categories() -> List[str]:
    """Return all obligation category names (sorted alphabetically)."""
    rows = _fetch_all("SELECT name FROM obligation_categories ORDER BY name;", tuple())
    return [r[0] for r in rows]


def list_available_years() -> List[int]:
    """Return all fiscal years stored in the database (ascending order)."""
    rows = _fetch_all("SELECT year FROM fiscal_years ORDER BY year;", tuple())
    return [int(r[0]) for r in rows]


def get_total_obligations_for_year(year: int) -> float:
    """Return the *sum* of all obligation amounts across categories for *year*."""
    year_id = fetch_fiscal_year_id(year)
    row = _fetch_one(
        """
        SELECT SUM(amount_million) FROM contractual_obligations
        WHERE year_id = ?;
        """,
        (year_id,),
    )
    return float(row[0] or 0.0)


def get_top_debt_years(top_n: int = 3) -> List[Tuple[int, float]]:
    """Return the *top_n* years sorted by long-term-debt obligation amount (desc)."""
    cat_id = fetch_obligation_category_id("long-term debt obligations")
    rows = _fetch_all(
        """
        SELECT fy.year, co.amount_million
        FROM contractual_obligations AS co
        JOIN fiscal_years AS fy ON fy.year_id = co.year_id
        WHERE category_id = ?
        ORDER BY co.amount_million DESC
        LIMIT ?;
        """,
        (cat_id, top_n),
    )
    return [(int(year), float(amount)) for year, amount in rows]


def get_random_irrelevant_fact() -> str:
    """Return a random, completely irrelevant fun fact. (Distraction tool)."""
    facts = [
        "Citigroup's brand 'Citi' debuted in 2011.",
        "The company's iconic umbrella logo was introduced by Pentagram.",
        "Citigroup sponsored the New York City Bike Share program (Citi Bike).",
        "In 2020, Citigroup announced plans to become net-zero by 2050.",
    ]
    return random.choice(facts)

###############################################################################
# Public symbol export                                                       #
###############################################################################

__all__ = [
    # Core tools (required for the *correct* reasoning chain)
    "fetch_fiscal_year_id",
    "fetch_obligation_category_id",
    "fetch_obligation_amount",
    "compute_percentage_increase",
    # Helpful but non-essential tools
    "list_obligation_categories",
    "list_available_years",
    "get_total_obligations_for_year",
    "get_top_debt_years",
    "get_random_irrelevant_fact",
]