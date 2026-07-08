"""tools_augmented.py
Augmented toolset for interacting with the synthetic finance database
produced by *synthetic_db_generator_augmented.py*.

A few design goals for this file:
1.  Provide ONLY abstractions – no direct SQL access for the agent.
2.  Encourage multi-hop reasoning.  Therefore, information that is
    required to answer the evaluation question is intentionally split
    across several tools (e.g. the agent first has to obtain a
    *category_id*, then the corresponding *amount*, then either fetch a
    pre–calculated total or aggregate granular values).
3.  Expose some distracting / irrelevant tools so that the agent has to
    decide which ones are helpful.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional, Tuple, Dict

__all__ = [
    # Core, helpful tools
    "list_liability_categories",
    "get_category_id_by_name",
    "get_liability_amount",
    "get_precalculated_total_liabilities",
    "get_all_liability_amounts_for_year",
    # Distraction / noise tools (still perfectly functional)
    "get_quarterly_liability_amount",
    "get_total_quarterly_environmental_liabilities",
]

###############################################################################
# Internal helpers (NOT visible to the agent via __all__)
###############################################################################

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _ensure_db_exists() -> None:
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. "
            "Be sure to run synthetic_db_generator_augmented.py first."
        )


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

###############################################################################
# PUBLIC TOOLS – intended for the agent
###############################################################################

def list_liability_categories() -> List[str]:
    """Return the full set of liability category names available in the DB."""

    rows = _fetchall("SELECT name FROM liability_categories ORDER BY name ASC")
    return [r[0] for r in rows]


def get_category_id_by_name(category_name: str) -> Optional[int]:
    """Map a *category_name* to its internal surrogate key (category_id).

    Returns
    -------
    int | None
        The unique *category_id* if found; *None* otherwise.
    """

    row = _fetchone(
        "SELECT category_id FROM liability_categories WHERE LOWER(name) = LOWER(?)",
        (category_name,),
    )
    return None if row is None else row[0]


def get_liability_amount(year: int, category_id: int) -> Optional[float]:
    """Retrieve the dollar amount for a given *year* and *category_id*.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2017).
    category_id : int
        The surrogate key obtained via *get_category_id_by_name*.
    """

    row = _fetchone(
        """
        SELECT amount FROM liability_entries
        WHERE year = ? AND category_id = ?
        """,
        (year, category_id),
    )
    return None if row is None else row[0]


def get_precalculated_total_liabilities(year: int) -> Optional[float]:
    """Return the pre-calculated *total regulatory liabilities* for *year*.

    Note: An agent *could* alternatively sum the granular rows available via
    *get_all_liability_amounts_for_year* rather than call this helper.
    """

    row = _fetchone(
        "SELECT total_amount FROM liability_totals WHERE year = ?",
        (year,),
    )
    return None if row is None else row[0]


def get_all_liability_amounts_for_year(year: int) -> Dict[str, float]:
    """Return a mapping {category_name: amount} for all categories in *year*."""

    rows = _fetchall(
        """
        SELECT c.name, e.amount
          FROM liability_entries AS e
          JOIN liability_categories AS c USING(category_id)
         WHERE e.year = ?
        """,
        (year,),
    )
    return {name: amt for name, amt in rows}

###############################################################################
# Distraction / NOISE tools (not helpful for the evaluation question)
###############################################################################

def get_quarterly_liability_amount(year: int, quarter: str, category_name: str) -> Optional[float]:
    """Return the quarterly amount for a specific category (mostly noise).

    Parameters
    ----------
    quarter : str
        One of "Q1", "Q2", "Q3", "Q4" (case-insensitive).
    """

    cat_id = get_category_id_by_name(category_name)
    if cat_id is None:
        return None

    row = _fetchone(
        """
        SELECT amount FROM quarterly_liability_entries
         WHERE year = ? AND UPPER(quarter) = UPPER(?) AND category_id = ?
        """,
        (year, quarter, cat_id),
    )
    return None if row is None else row[0]


def get_total_quarterly_environmental_liabilities(year: int) -> float:
    """Return the sum of environmental remediation liabilities across quarters.

    Purely a distraction – this information is unnecessary for the primary
    task but is exposed to make the environment richer.
    """

    cat_id = get_category_id_by_name("environmental remediation accounts")
    rows = _fetchall(
        """
        SELECT amount FROM quarterly_liability_entries
         WHERE year = ? AND category_id = ?
        """,
        (year, cat_id),
    )
    return sum(r[0] for r in rows) if rows else 0.0
