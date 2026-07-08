"""tools_augmented.py
--------------------------------------------------------------------
High-level, human-readable tools that sit on top of the *augmented* 
synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.
Each tool has a clear natural-language docstring so that an LLM can
understand when and how to invoke it.

IMPORTANT
---------
* Direct / ad-hoc SQL access is **not** exposed to the agent.  All data
  access must flow through the abstractions defined here.
* A small set of deliberately distracting tools is included – they
  return valid but task-irrelevant information in order to increase the
  reasoning difficulty.
* Only the functions documented in the "TOOLS EXPOSED TO THE AGENT"
  section are intended to be callable by an agent.
"""

import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ------------------------------------------------------------------
#                         INTERNAL HELPERS
# ------------------------------------------------------------------

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SELECT and return *all* resulting rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: Tuple = ()):  # -> single value
    rows = _fetch_all(query, params)
    if not rows:
        raise ValueError("Query returned no rows – check input parameters.")
    return rows[0][0]

# ------------------------------------------------------------------
#                 TOOLS EXPOSED TO THE AGENT START HERE
# ------------------------------------------------------------------

# 1) COMPANY-LEVEL QUERIES ----------------------------------------------------

def list_company_names() -> List[str]:
    """
    Return the names of all companies contained in the database.  Useful if
    the agent needs to discover available entities before drilling down.
    """
    return [row[0] for row in _fetch_all("SELECT name FROM companies ORDER BY name")]


def get_company_id(company_name: str) -> int:
    """
    Given a company name (exact, case-insensitive match), return its unique
    numeric identifier.  Raises ValueError if the company does not exist.
    """
    return int(_fetch_one(
        "SELECT id FROM companies WHERE LOWER(name) = LOWER(?)", (company_name,)
    ))

# 2) RETIREMENT PLAN QUERIES --------------------------------------------------

def get_retirement_plan_ids(company_id: int, plan_type: str | None = None) -> List[int]:
    """
    Return IDs of retirement plans that belong to the specified company.  If
    `plan_type` (e.g. "401k", "Pension") is provided, the output is further
    filtered by that type.
    """
    if plan_type is None:
        rows = _fetch_all(
            "SELECT id FROM retirement_plans WHERE company_id = ? ORDER BY id",
            (company_id,),
        )
    else:
        rows = _fetch_all(
            "SELECT id FROM retirement_plans WHERE company_id = ? AND plan_type = ? ORDER BY id",
            (company_id, plan_type),
        )
    return [row[0] for row in rows]


def get_plan_type(plan_id: int) -> str:
    """
    Return the textual `plan_type` for the supplied plan ID.  Handy when the
    agent only knows the numeric ID but needs to inspect what it points to.
    """
    return str(_fetch_one("SELECT plan_type FROM retirement_plans WHERE id = ?", (plan_id,)))

# 3) CONTRIBUTION QUERIES -----------------------------------------------------

def get_quarterly_contributions(plan_id: int, year: int) -> List[int]:
    """
    Return a 4-element list with the contribution amounts (in whole dollars)
    for each quarter of the given year *in chronological order* (Q1..Q4).
    If no data exist for that (plan_id, year) combination a ValueError is raised.
    """
    rows = _fetch_all(
        """
        SELECT quarter, amount
        FROM contributions
        WHERE plan_id = ? AND year = ?
        ORDER BY quarter
        """,
        (plan_id, year),
    )
    if len(rows) != 4:
        raise ValueError("Expected 4 quarterly rows – data incomplete or missing.")

    # rows = [(quarter, amount), ...] sorted by quarter
    return [row[1] for row in rows]


def list_years_with_contributions(plan_id: int) -> List[int]:
    """
    List all distinct fiscal years for which quarterly contribution data exist
    for the supplied retirement plan.
    """
    return [row[0] for row in _fetch_all(
        "SELECT DISTINCT year FROM contributions WHERE plan_id = ? ORDER BY year", (plan_id,)
    )]

# 4) LIGHTWEIGHT NUMERIC UTILITIES -------------------------------------------

def calculate_percentage_change(old_value: int | float, new_value: int | float) -> float:
    """
    Compute the percentage change from `old_value` to `new_value` using the
    formula ((new − old) / old) × 100.  The result is returned as a float.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return (float(new_value) - float(old_value)) / float(old_value) * 100.0


# ------------------------------------------------------------------
#       *DECOY* / POTENTIALLY DISTRACTING BUT VALID INFORMATION
# ------------------------------------------------------------------

def get_total_company_contributions(company_id: int, year: int) -> int:
    """
    Return the *aggregate* of all retirement-related contributions (across
    *all* plans – 401k, pension, deferred comp, etc.) that a company made in
    a given year.  This number is **not** needed for the specific benchmark
    question but might look enticing to a less focused agent.
    """
    return int(_fetch_one(
        """
        SELECT SUM(amount)
        FROM contributions
        WHERE year = ? AND plan_id IN (
            SELECT id FROM retirement_plans WHERE company_id = ?
        )
        """,
        (year, company_id),
    ))


def get_average_quarterly_contribution(year: int) -> float:
    """
    Return the database-wide average (mean) contribution amount per quarter
    for the specified year.  Provided solely as a red herring.
    """
    return float(_fetch_one("SELECT AVG(amount) FROM contributions WHERE year = ?", (year,)))

# ------------------------------------------------------------------
# By default we expose **all** callables that do not start with an underscore
# so that smolagents ToolCallingAgent can automatically introspect them.
# ------------------------------------------------------------------

__all__ = [
    name
    for name, obj in globals().items()
    if callable(obj) and not name.startswith("_")
]
