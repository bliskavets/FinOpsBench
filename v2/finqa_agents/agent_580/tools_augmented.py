"""tools_augmented.py – Step 6 (Augmented toolset)
=================================================
Higher-fidelity, business-level helpers that sit on top of the *augmented* SQL
schema created by `synthetic_db_generator_augmented.py`.

The objective remains to enable an agent to work out – through a multi-hop
reasoning chain – the answer to:
    "How many total stock options were granted in 2014 and 2015 combined?"

Design notes
------------
1.  We intentionally expose *several* orthogonal lookup paths (company →
    division → program → grants) so that a correct solution can be pieced
    together – yet careless aggregation across all programs/divisions may lead
    to an *incorrect* answer because some rows are distractors.
2.  Only **abstract** helpers are exposed; there is *no* direct SQL execution
    from the agent.
3.  All functions have rich doc-strings that double as the formal tool
    description consumed by tool-calling frameworks.
"""
from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple

_DB_PATH = "synthetic_finance.db"  # default location used by the generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection (auto-closing via context manager)."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row  # access columns by name
    return conn

# ---------------------------------------------------------------------------
# Company-level helpers
# ---------------------------------------------------------------------------

def list_companies() -> List[Tuple[int, str]]:
    """Return a list of (company_id, company_name) pairs sorted by name."""
    with _get_connection() as conn:
        rows = conn.execute("SELECT company_id, name FROM company ORDER BY name;").fetchall()
    return [(r["company_id"], r["name"]) for r in rows]


def get_company_id_by_name(company_name: str) -> int:
    """Return the *company_id* for *company_name* (case-insensitive).

    Raises
    ------
    KeyError – if the company is not found.
    """
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT company_id FROM company WHERE LOWER(name) = LOWER(?);",
            (company_name,),
        ).fetchone()
    if row is None:
        raise KeyError(f"Company '{company_name}' not found.")
    return int(row["company_id"])

# ---------------------------------------------------------------------------
# Division-level helpers
# ---------------------------------------------------------------------------

def list_divisions_for_company(company_id: int) -> List[Tuple[int, str]]:
    """Return [(division_id, name), …] that belong to *company_id*."""
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT division_id, name FROM division WHERE company_id = ? ORDER BY name;",
            (company_id,),
        ).fetchall()
    return [(r["division_id"], r["name"]) for r in rows]

# ---------------------------------------------------------------------------
# Program-level helpers
# ---------------------------------------------------------------------------

def list_programs_for_division(
    division_id: int, *, award_type: str | None = None
) -> List[Tuple[int, str]]:
    """Return [(program_id, program_name), …] for *division_id*.

    Parameters
    ----------
    division_id – target business division.
    award_type  – optional filter (e.g., 'stock_options').  When provided, only
                  programs matching the type are returned.
    """
    query = "SELECT program_id, name FROM grant_program WHERE division_id = ?"
    params: list = [division_id]
    if award_type is not None:
        query += " AND award_type = ?"
        params.append(award_type)
    query += " ORDER BY name;"

    with _get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [(r["program_id"], r["name"]) for r in rows]


def list_programs_for_company(
    company_id: int, *, award_type: str | None = None
) -> List[Tuple[int, str, int]]:
    """Return [(program_id, program_name, division_id), …] across *company_id*.

    Useful for discovering all plans without iterating over each division
    individually.
    """
    query = (
        """SELECT p.program_id, p.name, p.division_id\n               FROM grant_program AS p\n               JOIN division AS d USING(division_id)\n              WHERE d.company_id = ?"""
    )
    params: list = [company_id]
    if award_type is not None:
        query += " AND p.award_type = ?"
        params.append(award_type)
    query += " ORDER BY p.name;"

    with _get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [(r["program_id"], r["name"], r["division_id"]) for r in rows]


def get_program_metadata(program_id: int) -> Dict[str, str | int]:
    """Return a dictionary with details for *program_id*.

    Keys: program_id, division_id, name, award_type.
    Raises KeyError if program does not exist.
    """
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT program_id, division_id, name, award_type FROM grant_program WHERE program_id = ?;",
            (program_id,),
        ).fetchone()
    if row is None:
        raise KeyError(f"Program id {program_id} not found.")
    return dict(row)

# ---------------------------------------------------------------------------
# Grant-year helpers
# ---------------------------------------------------------------------------

def get_grant_years_for_program(program_id: int) -> List[int]:
    """Return all fiscal years recorded for *program_id* (sorted)."""
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT fiscal_year FROM grant_year_details WHERE program_id = ? ORDER BY fiscal_year;",
            (program_id,),
        ).fetchall()
    return [int(r["fiscal_year"]) for r in rows]


def get_grants_awarded(program_id: int, fiscal_year: int) -> int:
    """Return the number of *grants_awarded* for the (program, year) pair.

    Raises KeyError if no such record exists.
    """
    with _get_connection() as conn:
        row = conn.execute(
            """SELECT grants_awarded\n                 FROM grant_year_details\n                WHERE program_id = ? AND fiscal_year = ?;""",
            (program_id, fiscal_year),
        ).fetchone()
    if row is None:
        raise KeyError(
            f"No grant record found for program {program_id} in fiscal year {fiscal_year}."
        )
    return int(row["grants_awarded"])

# ---------------------------------------------------------------------------
# Convenience aggregators (can mislead a careless agent!)
# ---------------------------------------------------------------------------

def total_grants_for_company_year(
    company_id: int, fiscal_year: int, *, award_type: str | None = None
) -> int:
    """Return **aggregate** grants across *all* programs of *company_id* for *year*.

    If *award_type* is provided, the aggregation is limited accordingly.  This
    helper can be tempting but may produce *incorrect* answers if the caller
    does not apply the right award-type filter or ignores program-level nuances.
    """
    query = (
        """SELECT SUM(g.grants_awarded)\n               FROM grant_year_details AS g\n               JOIN grant_program AS p USING(program_id)\n               JOIN division      AS d USING(division_id)\n              WHERE d.company_id = ? AND g.fiscal_year = ?"""
    )
    params: list = [company_id, fiscal_year]
    if award_type is not None:
        query += " AND p.award_type = ?"
        params.append(award_type)

    with _get_connection() as conn:
        val = conn.execute(query, params).fetchone()[0]
    return 0 if val is None else int(val)

# ---------------------------------------------------------------------------
# Simple arithmetic helpers – sometimes handy for an LLM
# ---------------------------------------------------------------------------

def add_numbers(a: int, b: int) -> int:
    """Return *a + b* (two-operand convenience)."""
    return a + b


def sum_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of all integers in *numbers*."""
    return sum(numbers)
