"""tools_augmented.py
================================
Higher-level helper functions that sit on top of the *augmented* synthetic_finance.db
schema produced by `synthetic_db_generator_augmented.py`.

The objective of this toolkit is **not** to expose raw SQL to the language
model but rather to present domain-aligned building blocks it can compose in
order to ultimately answer questions about credit facilities and their
sub-limits.

The available tables (refresher):
  • companies
  • credit_facilities
  • loc_rules
  • loans_drawn (noise)

The answer to the evaluation question (letters-of-credit capacity for the
August-2021 facility) can be obtained by chaining 2–3 of the *useful* tools
below, yet the file also includes deliberately distracting utilities.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Tuple, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helpers (not exposed to the agent directly)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a SELECT expected to yield a single row (or None)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SELECT that may yield many rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools – these functions are meant to be callable by the agent.
# ---------------------------------------------------------------------------

# ---- Discovery utilities ---------------------------------------------------

def list_companies() -> List[str]:
    """Return a list of all company names contained in the database."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY id")
    return [r[0] for r in rows]


def list_company_credit_facilities(company_name: str, *, active_only: bool = True) -> List[str]:
    """Return a list of *facility codes* for the given company.

    Args:
        company_name: Exact company name as returned by `list_companies()`.
        active_only : If True (default) include only rows whose `is_active` = 1.

    The function purposefully returns the *code* (short identifier) rather than
    the more verbose description so that an additional lookup is required to
    obtain human-readable attributes (maturity date, commitment, etc.). This
    increases the number of reasoning hops the agent must perform.
    """
    query = (
        "SELECT cf.facility_code "
        "FROM credit_facilities cf JOIN companies c ON cf.company_id = c.id "
        "WHERE c.name = ? "
        + ("AND cf.is_active = 1 " if active_only else "") +
        "ORDER BY cf.facility_code"
    )
    rows = _fetch_all(query, (company_name,))
    return [r[0] for r in rows]


# ---- Attribute-level accessors --------------------------------------------

def get_facility_overview(facility_code: str) -> Dict[str, str | int]:
    """Return key attributes for a facility, packaged in a dictionary.

    Keys returned:
        description               – human readable name
        currency                  – e.g. "USD"
        commitment_million        – integer total commitment
        start_date                – YYYY-MM-DD
        maturity_date             – YYYY-MM-DD
        is_active                 – 1 / 0
    """
    row = _fetch_one(
        "SELECT description, currency, total_commitment_million, start_date, maturity_date, is_active "
        "FROM credit_facilities WHERE facility_code = ?",
        (facility_code,),
    )
    if row is None:
        raise ValueError(f"Facility '{facility_code}' not found.")

    desc, cur, commit, start, maturity, active = row
    return {
        "description": desc,
        "currency": cur,
        "commitment_million": int(commit),
        "start_date": start,
        "maturity_date": maturity,
        "is_active": active,
    }


def get_loc_percentage(facility_code: str, as_of_date: str | None = None) -> int:
    """Return the maximum LOC percentage for a facility.

    If `as_of_date` (YYYY-MM-DD) is supplied, the function filters rules whose
    `effective_date` is **on or before** that date and takes the most recent
    one.  Without the parameter, the rule with the latest effective_date is
    returned.  Only integer percentages are returned.
    """
    if as_of_date:
        rows = _fetch_all(
            "SELECT max_loc_pct FROM loc_rules WHERE facility_id = ("
            "SELECT id FROM credit_facilities WHERE facility_code = ?) "
            "AND effective_date <= ? ORDER BY effective_date DESC LIMIT 1",
            (facility_code, as_of_date),
        )
    else:
        rows = _fetch_all(
            "SELECT max_loc_pct FROM loc_rules WHERE facility_id = ("
            "SELECT id FROM credit_facilities WHERE facility_code = ?) "
            "ORDER BY effective_date DESC LIMIT 1",
            (facility_code,),
        )
    if not rows:
        raise ValueError(f"No LOC rule found for facility '{facility_code}'.")
    return int(rows[0][0])


# ---- Convenience (potential trap) helpers ---------------------------------

def facilities_maturing_in(company_name: str, year: int) -> List[str]:
    """Return facility codes whose maturity falls in the supplied calendar year.

    This helper is provided for convenience but still returns *codes* so the
    agent needs additional calls to retrieve further information.
    """
    rows = _fetch_all(
        "SELECT cf.facility_code FROM credit_facilities cf "
        "JOIN companies c ON c.id = cf.company_id "
        "WHERE c.name = ? AND substr(cf.maturity_date, 1, 4) = ?",
        (company_name, str(year)),
    )
    return [r[0] for r in rows]


def get_total_drawn_amount(facility_code: str) -> int:
    """Return the *aggregate* amount that has been drawn under the facility (in millions).

    This data is NOT required for the target question but serves as additional
    noise which may attract the agent to irrelevant reasoning paths.
    """
    rows = _fetch_all(
        "SELECT COALESCE(SUM(amount_million), 0) FROM loans_drawn "
        "WHERE facility_id = (SELECT id FROM credit_facilities WHERE facility_code = ?)",
        (facility_code,),
    )
    return int(rows[0][0])


# ---- Final computation shortcut (rarely necessary) -------------------------

def compute_loc_sub_limit_million(facility_code: str) -> int:
    """Return the dollar amount (in millions) that can be issued as LOC.

    This is a one-shot helper which internally multiplies commitment by the
    LOC percentage.  The *correct* evaluation plan purposely *avoids* using
    this shortcut so that the reasoning chain remains multi-hop.  Its presence
    increases branching factor for un-guided agents.
    """
    overview = get_facility_overview(facility_code)
    pct = get_loc_percentage(facility_code)
    return overview["commitment_million"] * pct // 100
