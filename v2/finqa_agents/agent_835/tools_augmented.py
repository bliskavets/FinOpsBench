import sqlite3
from typing import List, Tuple

"""
A richer toolbox that works on top of the *augmented* synthetic database
(`synthetic_finance.db`).  None of the helpers exposes full SQL access – they
only return small typed Python objects so that an autonomous agent has to
compose several calls to solve a task.

The functions are deliberately granular so that a correct solution to the
sample question (average DC-plan expense for U.K. in 2016-2018) requires more
than one hop:
    1) resolve the region id
    2) resolve the calendar-year ids
    3) resolve the plan-type id ("DC")
    4) fetch the amount for every year
    5) aggregate with `compute_average`

Several auxiliary helpers are provided as *distractors* (e.g. currency
conversion, total expenses across all plan types) – they are correct but not
needed to obtain the final answer.  An inattentive agent may pick them and
produce a wrong result.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal low-level util – **not exported**
# ---------------------------------------------------------------------------

def _query_single_row(query: str, params: Tuple) -> Tuple:
    """Execute a SQL that must return exactly one row and return it."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No result for params {params}")
    return row


def _query_multiple_rows(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Dimension helpers – **ids are required by the fact table**
# ---------------------------------------------------------------------------

def list_regions() -> List[str]:
    """Return all available region names (alphabetically sorted)."""
    rows = _query_multiple_rows("SELECT name FROM regions ORDER BY name", ())
    return [r[0] for r in rows]


def get_region_id(name: str) -> int:
    """Translate a human-readable region name into its internal numeric id."""
    (rid,) = _query_single_row("SELECT id FROM regions WHERE name = ?", (name,))
    return int(rid)


def list_years() -> List[int]:
    """Return all calendar years present in the DB (ascending)."""
    rows = _query_multiple_rows("SELECT year FROM calendar_years ORDER BY year")
    return [r[0] for r in rows]


def get_calendar_year_id(year: int) -> int:
    """Return the surrogate id for a given calendar year (e.g. 2018 → 5)."""
    (yid,) = _query_single_row("SELECT id FROM calendar_years WHERE year = ?", (year,))
    return int(yid)


def list_plan_type_codes() -> List[str]:
    """Return all plan-type short codes (e.g. DC, DB, PR)."""
    rows = _query_multiple_rows("SELECT code FROM plan_types ORDER BY code")
    return [r[0] for r in rows]


def get_plan_type_id(code: str) -> int:
    """Translate a plan-type code (e.g. "DC") into the corresponding id."""
    (pid,) = _query_single_row("SELECT id FROM plan_types WHERE code = ?", (code,))
    return int(pid)

# ---------------------------------------------------------------------------
# Fact helpers
# ---------------------------------------------------------------------------

def get_expense(region_id: int, year_id: int, plan_type_id: int) -> float:
    """Return the amount (in millions) for the given dimension combination."""
    (amt,) = _query_single_row(
        """
        SELECT amount
        FROM plan_expenses
        WHERE region_id = ? AND year_id = ? AND plan_type_id = ?
        """,
        (region_id, year_id, plan_type_id),
    )
    return float(amt)


# ---------------------------------------------------------------------------
# Aggregations & utilities
# ---------------------------------------------------------------------------

def compute_average(values: List[float]) -> float:
    """Arithmetic mean of a non-empty list of numeric values."""
    if not values:
        raise ValueError("Cannot average an empty collection")
    return sum(values) / len(values)

# ––– Distractor helpers (correct but unnecessary for the target question) –––

def get_total_expense_region_year(region_name: str, year: int) -> float:
    """Sum expenses for *all* plan types of a region in a given year."""
    rid = get_region_id(region_name)
    yid = get_calendar_year_id(year)
    rows = _query_multiple_rows(
        """
        SELECT amount
        FROM plan_expenses
        WHERE region_id = ? AND year_id = ?
        """,
        (rid, yid),
    )
    return sum(amt for (amt,) in rows)


def convert_currency(amount: float, from_currency: str = "USD", to_currency: str = "EUR") -> float:
    """A toy currency converter that uses a fixed 1.1 USD→EUR rate (distractor)."""
    rate = 1.1 if (from_currency, to_currency) == ("USD", "EUR") else 1.0
    return round(amount / rate, 2)

# ---------------------------------------------------------------------------
__all__ = [
    "list_regions",
    "get_region_id",
    "list_years",
    "get_calendar_year_id",
    "list_plan_type_codes",
    "get_plan_type_id",
    "get_expense",
    "compute_average",
    # distractors
    "get_total_expense_region_year",
    "convert_currency",
]