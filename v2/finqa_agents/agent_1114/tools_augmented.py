import sqlite3
from typing import List, Optional, Tuple

"""
Expanded tool-set for the *augmented* synthetic finance database
==============================================================
All helpers below are thin, purpose-specific abstractions on top of the
SQLite database produced by `synthetic_db_generator_augmented.py`.

We intentionally expose the data through several small, fairly low-level
functions rather than one single "give me the answer" call.  An agent will
have to coordinate a few steps (at minimum: obtain the internal `year_id`,
fetch the two required numbers, then perform an arithmetic calculation)
which makes the evaluation environment more challenging.

Only a subset of the tools is strictly necessary for the question at
hand; the remainder are included as plausible but potentially distracting
alternatives that an agent might choose to explore.
"""

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)                                 
# ---------------------------------------------------------------------------

def _query_single(sql: str, params: tuple = ()) -> Optional[Tuple]:
    """Run a query expected to return **at most** one row; return the row."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row


def _query_all(sql: str, params: tuple = ()) -> List[Tuple]:
    """Run a query expected to return *many* rows; return the rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public, tool-callable API                                                   
# ---------------------------------------------------------------------------

def get_year_id(year: int) -> Optional[int]:
    """
    Return the internal surrogate key (year_id) for a given fiscal `year`.
    This id is required by several other helper tools.
    """
    row = _query_single("SELECT id FROM years WHERE year = ?;", (year,))
    return None if row is None else row[0]


def list_income_categories(year_id: int) -> List[str]:
    """
    Return **all** income / expense categories that have an entry for the
    supplied `year_id`.  Useful for an agent that first wants to inspect the
    data layout before drilling down into specific components.
    """
    rows = _query_all(
        """
        SELECT c.name
        FROM income_amounts ia
        JOIN categories c ON c.id = ia.category_id
        WHERE ia.year_id = ?
        ORDER BY c.name;
        """,
        (year_id,),
    )
    return [r[0] for r in rows]


def get_component_amount(year_id: int, category_name: str) -> Optional[float]:
    """
    Retrieve the *amount* (in millions of USD) recorded for a given
    `category_name` in the fiscal period identified by `year_id`.
    Returns `None` if either the year or the category does not exist in the
    database.
    """
    row = _query_single(
        """
        SELECT ia.amount
        FROM income_amounts ia
        JOIN categories c ON c.id = ia.category_id
        WHERE ia.year_id = ? AND lower(c.name) = lower(?);
        """,
        (year_id, category_name),
    )
    return None if row is None else row[0]

# --- Convenience aliases focussed on the two critical components -----------

def get_interest_and_dividend_income_by_year_id(year_id: int) -> Optional[float]:
    """
    Shorthand wrapper that internally calls `get_component_amount` with the
    canonical category name "interest and dividend income".
    """
    return get_component_amount(year_id, "interest and dividend income")


def get_other_expense_net_by_year_id(year_id: int) -> Optional[float]:
    """Wrapper for the negative component labelled "other expense net"."""
    return get_component_amount(year_id, "other expense net")

# ---------------------------------------------------------------------------
# Pre-calculated totals (single hop access)                                   
# ---------------------------------------------------------------------------

def get_total_other_income_and_expense_by_year_id(year_id: int) -> Optional[float]:
    """
    Fetch the *pre-calculated* total of "other income and expense" for a
    fiscal period.  These numbers match the values referenced in the
    scenario narrative (e.g. 155 for 2010).
    """
    row = _query_single(
        """
        SELECT total
        FROM additional_totals
        WHERE year_id = ? AND segment = 'other_income_and_expense';
        """,
        (year_id,),
    )
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Some extra — potentially distracting — helper utilities                    
# ---------------------------------------------------------------------------

def sum_positive_income_components(year_id: int) -> float:
    """
    Return the aggregate of *positive* income components for the period.
    Mostly noise: this figure is **not** required to solve the main task but
    mimics a common analytical KPI.
    """
    rows = _query_all(
        """
        SELECT amount FROM income_amounts
        WHERE year_id = ? AND amount > 0;
        """,
        (year_id,),
    )
    return sum(r[0] for r in rows)


def get_all_years() -> List[int]:
    """Return every fiscal year present in the database (ascending order)."""
    rows = _query_all("SELECT year FROM years ORDER BY year;")
    return [r[0] for r in rows]
