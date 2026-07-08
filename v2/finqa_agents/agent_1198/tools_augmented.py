import sqlite3
from typing import List, Dict, Tuple

"""
Augmented Tools (Step-6)
========================
These tools constitute the only interface that an autonomous agent will
be given for reasoning over the *augmented* synthetic database produced
by `synthetic_db_generator_augmented.py`.

Design principles
-----------------
1.  No direct SQL access is exposed – only well-named, task-oriented
    helper functions.
2.  The information required to solve the target question is available
    *but* is intentionally split across several tools so the agent must
    chain calls together.
3.  Additional, irrelevant helper functions are provided.  They return
    valid data yet are **not** needed for the correct answer.  Their
    purpose is to increase the search space and therefore the difficulty
    of the environment.

Units & Conversions
-------------------
• All monetary amounts stored in the DB are expressed in **thousands of
  US dollars**.  Dedicated helpers are provided to convert to millions
  when necessary.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NON-EXPORTED)
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"  # default location (may be overridden by env var)


def _connect():
    return sqlite3.connect(_DB_PATH)


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a SELECT returning *many* rows."""
    with _connect() as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Tuple:
    """Execute a SELECT that should return a single row."""
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("Query returned no rows → %s" % query)
    return rows[0]

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_rent_years() -> List[int]:
    """Return *all* fiscal years for which rent details exist (sorted)."""
    rows = _fetchall(
        """
        SELECT DISTINCT fy.year
        FROM fiscal_year AS fy
        JOIN rent_expense_detail AS r ON r.fiscal_year_id = fy.id
        ORDER BY fy.year ASC;
        """
    )
    return [r[0] for r in rows]


def list_rent_types_for_year(year: int) -> List[str]:
    """Return the different rent categories (e.g. headquarters, warehouse) recorded for a given fiscal year."""
    rows = _fetchall(
        """
        SELECT DISTINCT r.rent_type
        FROM rent_expense_detail AS r
        JOIN fiscal_year AS fy ON fy.id = r.fiscal_year_id
        WHERE fy.year = ?
        ORDER BY r.rent_type ASC;
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_rent_amount_thousand(year: int, rent_type: str) -> float:
    """Retrieve the *thousands* amount for a specific rent component in a given year."""
    amt, = _fetchone(
        """
        SELECT r.amount_thousand
        FROM rent_expense_detail AS r
        JOIN fiscal_year AS fy ON fy.id = r.fiscal_year_id
        WHERE fy.year = ? AND r.rent_type = ?;
        """,
        (year, rent_type),
    )
    return float(amt)


def get_total_rent_for_year_thousand(year: int) -> float:
    """Return the sum of *all* rent components for a fiscal year (still in thousands)."""
    total, = _fetchone(
        """
        SELECT SUM(r.amount_thousand)
        FROM rent_expense_detail AS r
        JOIN fiscal_year AS fy ON fy.id = r.fiscal_year_id
        WHERE fy.year = ?;
        """,
        (year,),
    )
    if total is None:
        raise ValueError(f"No rent data for fiscal year {year}.")
    return float(total)


# -----------------------  Lease-total related tools  -----------------------

def get_lease_total_thousand(category: str = "operating") -> float:
    """Return the *thousands* amount for the given lease *category* (e.g. operating, finance)."""
    amt, = _fetchone(
        """
        SELECT amount_thousand
        FROM lease_totals
        WHERE LOWER(category) = LOWER(?)
          AND description LIKE '%total future minimum lease payments%';
        """,
        (category,),
    )
    return float(amt)


# -----------------------  Conversion utilities  ---------------------------

def convert_thousand_to_million(amount_thousand: float) -> float:
    """Helper to convert a value expressed in thousands → millions (divide by 1 000)."""
    return amount_thousand / 1000.0


# ---------------------------------------------------------------------------
# Decoy / non-essential helpers – may distract poorly-reasoning agents
# ---------------------------------------------------------------------------

def get_finance_lease_total_thousand() -> float:
    """Return the future minimum payments for *finance* leases (irrelevant to the question)."""
    return get_lease_total_thousand("finance")


def get_capital_lease_total_thousand() -> float:
    """Return the future minimum payments for *capital* leases (irrelevant to the question)."""
    return get_lease_total_thousand("capital")


def get_average_component_rent_thousand(year: int) -> float:
    """Return the average value (in thousands) of all rent components for a given year. *Not needed for the main task.*"""
    total = get_total_rent_for_year_thousand(year)
    component_cnt = len(list_rent_types_for_year(year))
    return total / component_cnt if component_cnt else 0.0
