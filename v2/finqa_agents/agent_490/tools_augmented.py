"""tools_augmented.py

An expanded toolkit that operates on the *augmented* synthetic_finance.db
schema (see synthetic_db_generator_augmented.py).  All functions expose
semantically-meaningful slices of data so that a language-model agent must
compose several steps to obtain the final answer.  No raw SQL access is
provided.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Optional

###############################################################################
# Internal helpers (not exposed to the agent)                                #
###############################################################################

def _get_db_path() -> str:
    """Return the path of the SQLite database.

    The path can be overridden by setting the `SYNTHETIC_DB_PATH` environment
    variable.  If not set, the default file name *synthetic_finance.db* is
    used.
    """

    return os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run *query* and return **all** rows as a list of tuples."""
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run *query* and return the first row (or ``None`` if no rows)."""
    rows = _fetchall(query, params)
    return rows[0] if rows else None

###############################################################################
# Public agent-facing tools                                                   #
###############################################################################

# ---------------------------------------------------------------------------
# Company helpers
# ---------------------------------------------------------------------------

def list_company_ids_by_role(role: str) -> List[int]:  # noqa: D401
    """Return all *company_id* values whose **role** matches the given *role*.

    Parameters
    ----------
    role : str
        One of the role labels stored in the *companies* table – for example,
        "investee", "parent" or "third_party".

    Returns
    -------
    list[int]
        A list of integer *company_id* values.  The list is empty when no
        company matches the role.

    Example
    -------
    >>> ids = list_company_ids_by_role("investee")
    """

    rows = _fetchall(
        "SELECT company_id FROM companies WHERE role = ?;",
        (role,),
    )
    return [row[0] for row in rows]


def describe_company(company_id: int) -> str:  # noqa: D401
    """Return a human-readable name and role for *company_id* (for debugging)."""
    row = _fetchone(
        "SELECT name, role FROM companies WHERE company_id = ?;",
        (company_id,),
    )
    if row is None:
        raise ValueError(f"No company with ID {company_id} found.")
    name, role = row
    return f"{name} ({role})"

# ---------------------------------------------------------------------------
# Surety-bond helpers
# ---------------------------------------------------------------------------

def get_outstanding_surety_bond(company_id: int, year: int) -> float:  # noqa: D401
    """Return the outstanding surety-bond amount (USD millions).

    Parameters
    ----------
    company_id : int
        Primary-key value from *companies*.
    year : int
        Calendar year of interest.
    """

    row = _fetchone(
        """
        SELECT outstanding_amt
        FROM surety_bonds
        WHERE company_id = ? AND year = ?;
        """,
        (company_id, year),
    )
    if row is None:
        raise ValueError(
            f"No surety-bond record for company_id={company_id}, year={year}."
        )
    return float(row[0])


def total_surety_bonds_for_role(role: str, year: int) -> float:  # noqa: D401
    """Aggregate outstanding surety-bond amounts for *role* during *year*.

    The function internally calls `list_company_ids_by_role` and
    `get_outstanding_surety_bond`, so an agent could replicate the logic with
    multiple hops if desired, but the single-call helper is provided for
    convenience.  This dual availability increases the branching factor in an
    agent's action space.
    """

    company_ids = list_company_ids_by_role(role)
    if not company_ids:
        raise ValueError(f"No companies with role '{role}' found.")

    total = 0.0
    for cid in company_ids:
        total += get_outstanding_surety_bond(cid, year)
    return total

# ---------------------------------------------------------------------------
# Letters-of-credit helpers (distractor functions)
# ---------------------------------------------------------------------------

def get_letters_of_credit(year: int) -> float:  # noqa: D401
    """Return the letter-of-credit amount (USD millions) outstanding in *year*.

    This figure is mentioned in the source disclosure but is **irrelevant** to
    the ratio calculation the user asked for.  The tool is provided to tempt
    overly-greedy search strategies.
    """

    row = _fetchone(
        "SELECT loc_amount FROM letters_of_credit WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"No letters-of-credit record for year {year}.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Generic math helpers (ported from the original toolset)                     #
# ---------------------------------------------------------------------------

def round_down_to_nearest_50(amount: float) -> float:  # noqa: D401
    """Round *amount* **down** to the nearest 50 (same semantics as v1)."""
    return (amount // 50.0) * 50.0


def calculate_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:  # noqa: D401
    """Return *numerator / denominator* rounded to *decimals* decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a ratio.")
    return round(numerator / denominator, decimals)

