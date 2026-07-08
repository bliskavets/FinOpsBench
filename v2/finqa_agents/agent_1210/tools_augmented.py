"""Augmented toolset for interacting with the synthetic finance database.
Every public function in this file can be invoked by an external agent.  The
helper (prefixed with an underscore) functions are *not* meant to be called
by the agent – they are just thin wrappers around sqlite.  The goal is to
expose only high-level, human-readable tool abstractions (no raw SQL).
"""

import sqlite3
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"  # Default location for the auto-generated DB.

def _fetchall(query: str, params: Union[Tuple, List] = ()) -> List[Tuple]:
    """Run a SELECT query and return *all* rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Union[Tuple, List] = ()) -> Tuple:
    """Run a SELECT query that should return exactly one row."""
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("No data returned for the requested query.")
    return rows[0]

# ---------------------------------------------------------------------------
# Public tools (available to the agent)
# ---------------------------------------------------------------------------

def list_all_period_names() -> List[str]:
    """
    Return the names of all reporting periods present in the database
    (e.g. "2008", "2013 and thereafter").  This allows an agent to iterate
    over each period when gathering detailed figures.
    """
    rows = _fetchall("SELECT period_name FROM periods ORDER BY id")
    return [r[0] for r in rows]


def list_obligation_types(period_name: str) -> List[str]:
    """
    Given a period name, list all obligation types recorded for that period.
    Example obligation types: "rent" (relevant), "equipment_lease",
    "vehicle_lease", etc.
    """
    rows = _fetchall(
        """
        SELECT DISTINCT obligation_type
        FROM obligations
        JOIN periods ON periods.id = obligations.period_id
        WHERE periods.period_name = ?
        """,
        (period_name,),
    )
    return [r[0] for r in rows]


def get_obligation_amount(period_name: str, obligation_type: str) -> float:
    """
    Retrieve the *amount* (in millions) of a specific obligation type for the
    given period.  If the specified combination does not exist an exception
    will be raised.
    """
    amount, = _fetchone(
        """
        SELECT amount
        FROM obligations
        JOIN periods ON periods.id = obligations.period_id
        WHERE periods.period_name = ? AND obligations.obligation_type = ?
        """,
        (period_name, obligation_type),
    )
    return float(amount)


def get_sublease_income(period_name: str) -> float:
    """
    Return the sub-lease rental *income* (in millions) for a given period.
    Note: the value can be negative – reflecting that it offsets an expense.
    An agent may elect to use the absolute value when adding up the benefit.
    """
    amount, = _fetchone(
        """
        SELECT amount
        FROM sublease_income
        JOIN periods ON periods.id = sublease_income.period_id
        WHERE periods.period_name = ?
        """,
        (period_name,),
    )
    return float(amount)

# -------------------- Supplemental / Distractor tools ----------------------

def list_misc_income_categories(period_name: str) -> List[str]:
    """
    List the miscellaneous income categories recorded for a period.
    This information is *irrelevant* for answering the current task but is
    provided to enlarge the tool set and potentially distract simplistic
    agents.
    """
    rows = _fetchall(
        """
        SELECT DISTINCT category
        FROM misc_income
        JOIN periods ON periods.id = misc_income.period_id
        WHERE periods.period_name = ?
        """,
        (period_name,),
    )
    return [r[0] for r in rows]


def get_misc_income(period_name: str, category: str) -> float:
    """
    Return the miscellaneous income amount for the specified category within a
    particular period.  Purely a distractor for the current evaluation task.
    """
    amount, = _fetchone(
        """
        SELECT amount
        FROM misc_income
        JOIN periods ON periods.id = misc_income.period_id
        WHERE periods.period_name = ? AND misc_income.category = ?
        """,
        (period_name, category),
    )
    return float(amount)

# ---------------------------------------------------------------------------
# The exposed symbol list controls what gets picked up by `inspect`-based
# tool discovery in the evaluation harness.
# ---------------------------------------------------------------------------
__all__ = [
    "list_all_period_names",
    "list_obligation_types",
    "get_obligation_amount",
    "get_sublease_income",
    # distractor tools
    "list_misc_income_categories",
    "get_misc_income",
]