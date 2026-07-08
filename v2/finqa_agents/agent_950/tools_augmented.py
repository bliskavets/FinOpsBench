"""tools_augmented.py

High-level helper functions ("tools") that offer controlled, abstract access
to the *augmented* synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

Compared with the minimal tools layer, this version is intentionally more
fine-grained so that an agent must chain several calls to arrive at the final
answer.  A handful of additional helper tools that are *not* required for the
canonical solution are provided as potential distractors.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Any

# ---------------------------------------------------------------------------
# Configuration --------------------------------------------------------------
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the finance DB."""
    target = Path(db_path) if db_path else DEFAULT_DB_PATH
    # immutable, read-only connection (use URI mode).
    return sqlite3.connect(f"file:{target.as_posix()}?mode=ro", uri=True)


def _fetchone(query: str, params: tuple[Any, ...] = ()) -> Any:
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None


def _fetchall(query: str, params: tuple[Any, ...] = ()) -> List[tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions ------------------------------------------------------
# ---------------------------------------------------------------------------

# 1) Company-level helpers ----------------------------------------------------

def list_company_names() -> List[str]:
    """Return the names of all companies available in the database."""
    rows = _fetchall("SELECT name FROM companies ORDER BY id;")
    return [r[0] for r in rows]


def find_company_ids_by_keyword(keyword: str) -> List[int]:
    """Return company IDs whose name contains the supplied keyword (case-insensitive)."""
    rows = _fetchall(
        """
        SELECT id FROM companies
        WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'
        ORDER BY id
        """,
        (keyword,),
    )
    return [r[0] for r in rows]

# 2) Period helpers -----------------------------------------------------------

def list_fiscal_years_for_company(company_id: int) -> List[int]:
    """Return all fiscal years for which *period* data exists for the given company."""
    rows = _fetchall(
        "SELECT fiscal_year FROM periods WHERE company_id = ? ORDER BY fiscal_year;",
        (company_id,),
    )
    return [r[0] for r in rows]


def get_period_id(company_id: int, fiscal_year: int) -> int | None:
    """Return the *period* ID for a given (company_id, fiscal_year) pair."""
    return _fetchone(
        "SELECT id FROM periods WHERE company_id = ? AND fiscal_year = ?;",
        (company_id, fiscal_year),
    )

# 3) Activity type helpers ----------------------------------------------------

def list_activity_type_names() -> List[str]:
    """Return all activity-type names (e.g., 'granted', 'vested')."""
    rows = _fetchall("SELECT name FROM activity_types ORDER BY id;")
    return [r[0] for r in rows]


def get_activity_type_id(activity_name: str) -> int | None:
    """Return the activity_type ID for a given activity name (case-insensitive exact match)."""
    return _fetchone(
        "SELECT id FROM activity_types WHERE LOWER(name) = LOWER(?);",
        (activity_name,),
    )

# 4) Stock-activity helpers ---------------------------------------------------

def get_shares_for_period_activity(period_id: int, activity_type_id: int) -> int | None:
    """Return the *shares* value for a given (period, activity_type) pair."""
    return _fetchone(
        """
        SELECT shares FROM stock_activity
        WHERE period_id = ? AND activity_type_id = ?;
        """,
        (period_id, activity_type_id),
    )

# Convenience wrapper (primary data tool) ------------------------------------

def get_shares(company_name: str, fiscal_year: int, activity_name: str) -> int:
    """Return share count for the specified company/year/activity.

    Steps performed internally (but still individually available as separate
    tools if an agent prefers):
        1. Resolve company ID by *exact* name match (case-insensitive).
        2. Resolve period ID for the specified fiscal year.
        3. Resolve activity_type ID for the activity name.
        4. Return the associated *shares* value.
    """
    # 1) Company --------------------------------------------------------------
    c_id = _fetchone(
        "SELECT id FROM companies WHERE LOWER(name) = LOWER(?);", (company_name,)
    )
    if c_id is None:
        raise ValueError(f"Company not found: {company_name!r}")

    # 2) Period ---------------------------------------------------------------
    p_id = get_period_id(c_id, fiscal_year)
    if p_id is None:
        raise ValueError(
            f"No data for {company_name} in fiscal year {fiscal_year}.")

    # 3) Activity type --------------------------------------------------------
    a_id = get_activity_type_id(activity_name)
    if a_id is None:
        raise ValueError(f"Unknown activity type: {activity_name!r}")

    # 4) Shares ---------------------------------------------------------------
    shares = get_shares_for_period_activity(p_id, a_id)
    if shares is None:
        raise ValueError(
            f"No share data for {company_name} {fiscal_year} activity {activity_name!r}")
    return int(shares)

# 5) Ratio helper (optional but available) -----------------------------------

def compute_ratio(company_name: str, fiscal_year: int, numerator_activity: str, denominator_activity: str) -> float:
    """Compute the ratio of shares between two activity types for a company/year."""
    num = get_shares(company_name, fiscal_year, numerator_activity)
    den = get_shares(company_name, fiscal_year, denominator_activity)
    if den == 0:
        raise ZeroDivisionError("Denominator shares is zero; cannot compute ratio.")
    return num / den

# 6) Distractor / supplementary tools ----------------------------------------

def get_fair_value(company_name: str, fiscal_year: int, activity_name: str) -> float:
    """Return the fair-value figure for a given company/year/activity (not needed for the main task)."""
    # Implementation parallels get_shares --- same resolution steps.
    c_id = _fetchone(
        "SELECT id FROM companies WHERE LOWER(name) = LOWER(?);", (company_name,)
    )
    if c_id is None:
        raise ValueError("Company not found.")
    p_id = get_period_id(c_id, fiscal_year)
    if p_id is None:
        raise ValueError("Period not found.")
    a_id = get_activity_type_id(activity_name)
    if a_id is None:
        raise ValueError("Activity type not found.")

    # Join stock_activity -> activity_fair_values to fetch the value.
    value = _fetchone(
        """
        SELECT afv.fair_value
        FROM stock_activity sa
        JOIN activity_fair_values afv ON afv.stock_activity_id = sa.id
        WHERE sa.period_id = ? AND sa.activity_type_id = ?;
        """,
        (p_id, a_id),
    )
    if value is None:
        raise ValueError("Fair value not found.")
    return float(value)


def list_all_activity_records(company_name: str, fiscal_year: int) -> List[dict]:
    """Return *all* activity rows (name, shares, fair-value) for a company and fiscal year.

    This all-in-one function is largely redundant but may distract less
    disciplined agents since it produces large amounts of information.
    """
    c_id = _fetchone(
        "SELECT id FROM companies WHERE LOWER(name) = LOWER(?);", (company_name,)
    )
    if c_id is None:
        raise ValueError("Company not found.")
    p_id = get_period_id(c_id, fiscal_year)
    if p_id is None:
        raise ValueError("Period not found.")

    rows = _fetchall(
        """
        SELECT at.name, sa.shares, afv.fair_value
        FROM stock_activity sa
        JOIN activity_types at        ON at.id  = sa.activity_type_id
        JOIN activity_fair_values afv ON afv.stock_activity_id = sa.id
        WHERE sa.period_id = ?
        ORDER BY at.id;
        """,
        (p_id,),
    )
    result = [
        {"activity": r[0], "shares": r[1], "fair_value": r[2]} for r in rows
    ]
    return result

# ---------------------------------------------------------------------------
# Script mode (demo) ---------------------------------------------------------
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Quick self-test: compute the ratio for the target question.
    ratio = compute_ratio("Humana Inc.", 2007, "granted", "vested")
    print(f"Demo ratio (Humana 2007 granted/vested) = {ratio:.2f}")
