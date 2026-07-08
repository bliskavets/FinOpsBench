import sqlite3
from typing import List, Tuple, Dict

"""
 tools_augmented.py
 ------------------
 A richer set of abstractions that sit on top of the *augmented* finance
 database produced by `synthetic_db_generator_augmented.py`.

 The tables available are:
     lease_expense_summary(id, lease_type, currency)
     lease_expense_amounts(id, summary_id, fiscal_year, amount_million)

 The goal is to make the reasoning trajectory slightly longer than in the
 non-augmented setup.  Therefore, instead of exposing a single helper that
 gives the figure for a year straight away, the toolkit forces the agent to:

   1. Identify the correct lease category ("operating lease").
   2. Obtain the corresponding *summary_id* (there may be more than one if we
      decide to grow the DB later).
   3. Pull yearly amounts for that summary.
   4. Pick the two years of interest (2011 & 2012).
   5. Compute the percentage change with a generic math helper.

 Several other functions are exported that look attractive yet are *not*
 necessary to solve the task (potential distractions).
"""

DB_PATH = "synthetic_finance.db"  # Default path used by the evaluation harness


# ---------------------------------------------------------
# Internal helper (NOT exposed to the agent)
# ---------------------------------------------------------

def _run_query(query: str, params: tuple = ()):  # internal-only
    """Execute a read-only query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------
# Public tools (exposed to the agent)
# ---------------------------------------------------------

def list_available_lease_types() -> List[str]:
    """Return a list of distinct lease categories present in the DB.

    Example:
        >>> list_available_lease_types()
        ['operating lease', 'finance lease', 'short-term lease']
    """
    rows = _run_query("SELECT DISTINCT lease_type FROM lease_expense_summary")
    return [r[0] for r in rows]


def get_lease_summary_ids_by_type(lease_type: str) -> List[int]:
    """Given a lease category (e.g. 'operating lease'), return all matching
    *summary_id* values.

    While the current dataset contains a single summary per type, the schema
    allows multiple, so we purposefully return a list.
    """
    rows = _run_query(
        "SELECT id FROM lease_expense_summary WHERE lease_type = ?", (lease_type,)
    )
    return [r[0] for r in rows]


def get_year_amount_pairs_for_summary(summary_id: int) -> List[Tuple[int, float]]:
    """Fetch all (year, amount) pairs for the given *summary_id* sorted by year."""
    rows = _run_query(
        """
        SELECT fiscal_year, amount_million
          FROM lease_expense_amounts
         WHERE summary_id = ?
         ORDER BY fiscal_year
        """,
        (summary_id,),
    )
    return [(int(r[0]), float(r[1])) for r in rows]


def get_lease_amount_for_year(summary_id: int, year: int) -> float:
    """Return the amount (in millions USD) of lease expense for a specific
    *summary_id* and *year*.
    """
    rows = _run_query(
        """
        SELECT amount_million
          FROM lease_expense_amounts
         WHERE summary_id = ? AND fiscal_year = ?
        """,
        (summary_id, year),
    )
    if not rows:
        raise ValueError(f"No lease-expense data for summary_id={summary_id} year={year}.")
    return float(rows[0][0])


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """Generic percentage-change calculator.

    Returns a *floating-point* percent (not rounded).
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value must be non-zero to compute change.")
    return (new_value - old_value) / old_value * 100


# ---------------------------------------------------------
# Convenience helpers (could be used but are optional)
# ---------------------------------------------------------

def get_operating_lease_amount_for_year(year: int) -> float:
    """Shortcut: retrieve operating-lease amount for a particular year.

    Internally performs two hops (type → summary_id → amount) so it does *not*
    give the answer away for free but saves some plumbing if the agent has
    already identified the correct category.
    """
    summaries = get_lease_summary_ids_by_type("operating lease")
    if not summaries:
        raise ValueError("No operating-lease summary found in DB.")
    # In case multiple summaries exist we take the first one (they should be equivalent).
    summary_id = summaries[0]
    return get_lease_amount_for_year(summary_id, year)


def aggregate_total_expense_by_type(lease_type: str) -> Dict[int, float]:
    """Return a dict {year → amount} for *all* summaries of a given lease type.
    Mostly a distraction for this particular benchmark.
    """
    total_by_year: Dict[int, float] = {}
    for sid in get_lease_summary_ids_by_type(lease_type):
        for yr, amt in get_year_amount_pairs_for_summary(sid):
            total_by_year[yr] = total_by_year.get(yr, 0.0) + amt
    return total_by_year