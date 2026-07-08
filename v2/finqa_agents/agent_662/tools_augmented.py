"""
Tools for the *augmented* finance environment.
------------------------------------------------
Each function below is exposed to the agent as a tool-callable function.  The
functions purposefully expose only small, atomic pieces of information so that
answering a question typically requires multiple tool invocations (multi-hop
reasoning).

The tools sit on top of the SQLite database produced by
`synthetic_db_generator_augmented.py`.  Direct SQL access is *not* available to
the agent; instead the agent must use the abstractions defined here.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Optional, Dict

_DB_PATH: str = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
#                               DB access helper                              #
###############################################################################

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a **read-only** connection to the synthetic finance database."""

    path = db_path or _DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Database file '{path}' not found. Did you run the DB generator?"
        )
    # For simplicity we open with regular RW access; tests are local and safe.
    return sqlite3.connect(path)

###############################################################################
#                               Public TOOLS                                  #
###############################################################################

# NOTE: Each public function has a self-contained docstring.  smol-agents uses
#       these docstrings to expose tool metadata to the model.


def list_category_ids(basis_type: str | None = None) -> List[int]:
    """Return *all* category IDs present in the database.

    Parameters
    ----------
    basis_type : str | None, optional
        When provided (e.g. "GAAP", "Non-GAAP"), the list is filtered so that
        only categories having the specified basis_type are returned.

    Returns
    -------
    List[int]
        A list of integer `category_id` values.  The list may be empty when no
        category matches the filter.
    """

    query = "SELECT category_id FROM categories"
    params: Tuple = ()
    if basis_type is not None:
        query += " WHERE basis_type = ?"
        params = (basis_type,)

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return [int(row[0]) for row in cur.fetchall()]


def get_category_details(category_id: int) -> Dict[str, str]:
    """Retrieve name and basis_type for the given *category_id*.

    Returns a dictionary with the keys:
        - ``name``        : str  – human-readable category name
        - ``basis_type``  : str  – the accounting basis (e.g. GAAP)
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name, basis_type FROM categories WHERE category_id = ?",
            (category_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No category with id {category_id} was found.")
        return {"name": row[0], "basis_type": row[1]}


def get_category_id_by_name(name: str, basis_type: str) -> int:
    """Find a category ID by its *name* **and** *basis_type*.

    Parameters
    ----------
    name : str
        Case-insensitive match against the *name* column of ``categories``.
    basis_type : str
        Exact match on the basis_type column (e.g. "GAAP").

    Returns
    -------
    int
        The corresponding category_id.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT category_id
            FROM   categories
            WHERE  LOWER(name) = LOWER(?) AND basis_type = ?
            """,
            (name, basis_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Category with name '{name}' and basis '{basis_type}' not found."
            )
        return int(row[0])


def list_fiscal_years_for_category(category_id: int) -> List[int]:
    """Return a sorted list of *fiscal_year* values that exist for the category."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT fiscal_year
            FROM   capital_expenditures
            WHERE  category_id = ?
            ORDER BY fiscal_year ASC
            """,
            (category_id,),
        )
        return [int(r[0]) for r in cur.fetchall()]


def get_capital_expenditure(category_id: int, fiscal_year: int) -> float:
    """Return the *amount* (USD millions) for a single row in capital_expenditures.

    If no record exists for the specified pair, a ValueError is raised.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM   capital_expenditures
            WHERE  category_id = ? AND fiscal_year = ?
            """,
            (category_id, fiscal_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Capital expenditure not found for category {category_id} in year {fiscal_year}."
            )
        return float(row[0])


def calculate_percentage_decrease(previous_value: float, current_value: float) -> float:
    """Compute the percentage *decrease* from *previous_value* to *current_value*.

    The formula used is ``((prev - curr) / prev) * 100``.  The result is rounded
    to **two decimal places**.  A ValueError is raised if *previous_value* is
    zero to avoid division-by-zero.
    """
    if previous_value == 0:
        raise ValueError("previous_value cannot be zero.")
    pct = ((previous_value - current_value) / previous_value) * 100.0
    return round(pct, 2)

###############################################################################
#                         Additional (distractor) tools                       #
###############################################################################

def list_projects() -> List[Tuple[int, str]]:
    """Return a list of *(project_id, name)* for all projects in the database.

    This information is generally *not* required for the capital-expenditure
    question but may appear attractive to an uninformed agent.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT project_id, name FROM projects ORDER BY project_id;")
        return [(int(pid), str(name)) for pid, name in cur.fetchall()]


def get_project_total_expenditures(project_id: int) -> float:
    """Return the sum of *amount* across all entries in project_expenditures
    for the specified project_id.  Purely distractive.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(amount), 0.0)
            FROM   project_expenditures
            WHERE  project_id = ?
            """,
            (project_id,),
        )
        return float(cur.fetchone()[0] or 0.0)
