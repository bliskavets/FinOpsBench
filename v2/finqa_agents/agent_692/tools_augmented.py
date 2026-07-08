"""
Extended toolset for the augmented synthetic finance database
=============================================================
All functions in this module are meant to be *callable tools* for an
LLM-based agent.  Direct SQL access is NOT exposed; instead, the agent must
compose the abstractions below to navigate from a high-level business
concept (e.g. "Mastercard's severance plan") to the low-level numbers needed
for its calculations.

The database schema (see *synthetic_db_generator_augmented.py*) contains the
following relevant tables:
  • companies(company_id, company_name)
  • benefit_plans(plan_id, company_id, plan_name, plan_type)
  • plan_liabilities(plan_id, fiscal_year, liability_usd)
There are also several purely distracting tables (currencies, notes) for
extra realism; a handful of tools expose those as well.

The target benchmark question requires the ratio of the *accrued liability*
for Mastercard's severance plan in 2008 versus 2007.  To encourage multi-hop
reasoning, the tools purposely expose only small, incremental pieces of
information so that an agent must chain them together:
  1. identify the company → company_id
  2. locate the Severance benefit_plan → plan_id
  3. retrieve liabilities for two years → raw numbers
  4. compute the ratio → final answer

A few secondary tools are included to act as decoys; they are functional but
irrelevant to the specific benchmark question.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Optional

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _query_all(query: str, params: Tuple | List | Dict = ()) -> List[Tuple]:
    """Run a SELECT statement and return *all* rows as a list of tuples."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        con.close()


def _query_scalar(query: str, params: Tuple | List | Dict = ()) -> Optional[Tuple]:
    """Return the first column of the first row (or None if no rows)."""
    rows = _query_all(query, params)
    return None if not rows else rows[0][0]

# ---------------------------------------------------------------------------
# Primary tools (directly useful for answering the benchmark question)
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the names of all companies for which data exists."""
    rows = _query_all("SELECT company_name FROM companies ORDER BY company_name;")
    return [r[0] for r in rows]


def get_company_id(company_name: str) -> int:
    """Translate a human-readable company name into its internal company_id."""
    cid = _query_scalar(
        "SELECT company_id FROM companies WHERE company_name = ?;", (company_name,)
    )
    if cid is None:
        raise ValueError(f"Unknown company: {company_name!r}")
    return int(cid)


def list_company_plans(company_id: int, *, plan_type: str | None = None) -> List[Tuple[int, str, str]]:
    """List benefit plans for a given company.

    Args:
        company_id: numeric id from `get_company_id`.
        plan_type: optional filter (e.g. "Severance", "Pension").

    Returns: list of tuples (plan_id, plan_name, plan_type).
    """
    if plan_type is None:
        rows = _query_all(
            """
            SELECT plan_id, plan_name, plan_type
            FROM benefit_plans
            WHERE company_id = ?
            ORDER BY plan_id;
            """,
            (company_id,),
        )
    else:
        rows = _query_all(
            """
            SELECT plan_id, plan_name, plan_type
            FROM benefit_plans
            WHERE company_id = ? AND plan_type = ?
            ORDER BY plan_id;
            """,
            (company_id, plan_type),
        )
    return [(int(pid), name, ptype) for pid, name, ptype in rows]


def get_plan_liability(plan_id: int, fiscal_year: int) -> int:
    """Return the USD liability for *plan_id* in *fiscal_year*."""
    value = _query_scalar(
        """
        SELECT liability_usd
        FROM plan_liabilities
        WHERE plan_id = ? AND fiscal_year = ?;
        """,
        (plan_id, fiscal_year),
    )
    if value is None:
        raise ValueError(
            f"No liability recorded for plan_id={plan_id} in fiscal_year={fiscal_year}."
        )
    return int(value)


def list_plan_years(plan_id: int) -> List[int]:
    """Return all fiscal years that have liability data for *plan_id*."""
    rows = _query_all(
        "SELECT fiscal_year FROM plan_liabilities WHERE plan_id = ? ORDER BY fiscal_year;",
        (plan_id,),
    )
    return [int(r[0]) for r in rows]


def calculate_ratio(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Return `(numerator / denominator)` rounded to *decimals* decimal places as a string."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero while computing a ratio.")
    return f"{numerator / denominator:.{decimals}f}"

# ---------------------------------------------------------------------------
# Secondary / distractor tools (not needed for the benchmark answer)
# ---------------------------------------------------------------------------

def list_currencies() -> List[str]:
    """Return the ISO codes of all currencies stored in the DB."""
    rows = _query_all("SELECT iso_code FROM currencies ORDER BY iso_code;")
    return [r[0] for r in rows]


def get_usd_rate(iso_code: str) -> float:
    """Return the USD conversion rate for a given currency ISO code."""
    rate = _query_scalar(
        "SELECT usd_rate FROM currencies WHERE iso_code = ?;", (iso_code,)
    )
    if rate is None:
        raise ValueError(f"Unknown currency code: {iso_code}")
    return float(rate)


def get_random_company_note(company_id: int) -> str:
    """Return an arbitrary disclosure note for the given company (pure distraction)."""
    row = _query_scalar(
        "SELECT note_text FROM notes WHERE company_id = ? ORDER BY RANDOM() LIMIT 1;",
        (company_id,),
    )
    if row is None:
        raise ValueError(f"No notes found for company_id={company_id}")
    return str(row)
