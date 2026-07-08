import sqlite3
from typing import List, Tuple, Dict, Any

"""
Augmented Toolset for the Synthetic Finance Environment
======================================================
These tools provide *structured* access to the augmented database built by
`synthetic_db_generator_augmented.py`.  They purposely expose the information
in small, composable chunks so that answering the main question (percentage
change in Aon plc's total debt from 2014 to 2015) requires several hops.

The public functions defined here are the only entry-points that an agent can
use.  Nothing in this file gives the answer directly; it must be pieced
together.
"""

DB_PATH = "synthetic_finance.db"  # default path used by all helper fns

# -----------------------------------------------------------------------------
# Internal helpers (not intended for direct LLM calls)
# -----------------------------------------------------------------------------

def _ro_connection(db_path: str = DB_PATH):
    """Return a **read-only** SQLite connection."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# -----------------------------------------------------------------------------
# Public tools
# -----------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """Return the `company_id` whose `name` matches `company_name` (case-insensitive).

    Raises ValueError if the company is not found or if multiple matches exist.
    """
    con = _ro_connection()
    try:
        cur = con.cursor()
        cur.execute(
            """
            SELECT company_id FROM companies
            WHERE LOWER(name) = LOWER(?)
            """,
            (company_name,),
        )
        rows = cur.fetchall()
        if len(rows) == 0:
            raise ValueError(f"Company '{company_name}' not found")
        if len(rows) > 1:
            raise ValueError(f"Ambiguous company name '{company_name}' – multiple matches")
        return rows[0][0]
    finally:
        con.close()


def fetch_debt_components(company_id: int, fiscal_year: int) -> List[Tuple[str, float]]:
    """Return list of tuples (component_name, amount_mil) for the specified company & year."""
    con = _ro_connection()
    try:
        cur = con.cursor()
        cur.execute(
            """
            SELECT ct.name, dc.amount_mil
            FROM debt_components AS dc
            JOIN component_types AS ct ON ct.component_id = dc.component_id
            WHERE dc.company_id = ? AND dc.fiscal_year = ?
            """,
            (company_id, fiscal_year),
        )
        return cur.fetchall()
    finally:
        con.close()


def totalize_debt(components: List[Tuple[str, float]]) -> float:
    """Sum all component amounts and return the total.

    Example:
        rows_2015 = fetch_debt_components(aon_id, 2015)
        total_2015 = totalize_debt(rows_2015)
    """
    return sum(amount for _name, amount in components)


def compute_percentage_change(current_value: float, previous_value: float) -> float:
    """Compute percentage change from `previous_value` to `current_value`. Raises on div-by-zero."""
    if previous_value == 0:
        raise ValueError("Cannot compute percentage change from 0 base value")
    return (current_value - previous_value) / previous_value * 100.0

# -----------------------------------------------------------------------------
# Distraction / Non-essential helpers (could lure an inattentive agent)
# -----------------------------------------------------------------------------

def list_instruments(company_id: int, fiscal_year: int) -> List[Dict[str, Any]]:
    """Return instrument information for the company & year (pure noise w.r.t. the main task)."""
    con = _ro_connection()
    try:
        cur = con.cursor()
        cur.execute(
            """
            SELECT i.name, i.coupon_pct, i.maturity_year, ia.amount_mil
            FROM instrument_amounts AS ia
            JOIN instruments AS i ON i.instrument_id = ia.instrument_id
            WHERE ia.company_id = ? AND ia.fiscal_year = ?
            ORDER BY i.name
            """,
            (company_id, fiscal_year),
        )
        rows = cur.fetchall()
        return [
            {
                "name": r[0],
                "coupon_pct": r[1],
                "maturity_year": r[2],
                "amount_mil": r[3],
            }
            for r in rows
        ]
    finally:
        con.close()


def average_coupon_for_company(company_id: int) -> float:
    """Return the average coupon rate across all instruments tied to the company (noise)."""
    con = _ro_connection()
    try:
        cur = con.cursor()
        cur.execute(
            """
            SELECT AVG(i.coupon_pct)
            FROM instrument_amounts AS ia
            JOIN instruments AS i ON i.instrument_id = ia.instrument_id
            WHERE ia.company_id = ?
            """,
            (company_id,),
        )
        val = cur.fetchone()[0]
        if val is None:
            raise ValueError("No instruments found for company_id " + str(company_id))
        return float(val)
    finally:
        con.close()
