import sqlite3
from typing import List, Tuple, Dict, Optional

"""
Extended set of tools that operate on the *augmented* synthetic_finance.db.  
These tools are the only surface that an agent can use to retrieve information
from the database; direct SQL access is forbidden.

The design purposefully breaks the solution into multiple small hops so that an
agent has to compose several tools to reach the final answer.  A handful of
additional, distracting tools are also provided to increase the action space.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the local database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core plan-navigation tools (needed to solve the task)
# ---------------------------------------------------------------------------

def list_active_plans() -> List[Dict]:
    """Return a list with basic information for all active retirement plans.

    Each element is a dict with keys: plan_id, plan_type, category.
    """
    rows = _query_db(
        """
        SELECT plan_id, plan_type, category
        FROM plans
        WHERE is_active = 1;
        """,
    )
    return [
        {"plan_id": r[0], "plan_type": r[1], "category": r[2]} for r in rows
    ]

def get_plan_id(plan_type: str) -> int:
    """Return the unique plan_id for the given plan_type (e.g. "pension")."""
    rows = _query_db(
        """SELECT plan_id FROM plans WHERE plan_type = ? AND is_active = 1""",
        (plan_type,),
    )
    if not rows:
        raise ValueError(f"No active plan found for type '{plan_type}'.")
    return rows[0][0]


def get_assumption_values(
    plan_id: int,
    assumption_type: str,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> Dict[int, float]:
    """Fetch assumption values for a plan within an optional year range.

    Returns a dict {year: value_percent}.
    """
    query = """
        SELECT year, value_percent FROM assumptions
        WHERE plan_id = ? AND assumption_type = ?
    """
    params: List = [plan_id, assumption_type]

    if start_year is not None:
        query += " AND year >= ?"
        params.append(start_year)
    if end_year is not None:
        query += " AND year <= ?"
        params.append(end_year)

    rows = _query_db(query + " ORDER BY year", tuple(params))
    return {year: val for year, val in rows}


def get_assumption_value_for_year(plan_id: int, assumption_type: str, year: int) -> float:
    """Convenience wrapper to pull a single assumption value for an exact year."""
    values = get_assumption_values(plan_id, assumption_type, start_year=year, end_year=year)
    if year not in values:
        raise ValueError(
            f"No {assumption_type} found for plan_id={plan_id} in {year}.")
    return values[year]

# ---------------------------------------------------------------------------
# Generic math / formatting helpers
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Standard ((new − old)/old)*100 calculation."""
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Return a value rendered as an X.Y% string with fixed decimals."""
    rounded = round(value, decimals)
    return f"{rounded:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Additional (potentially distracting) tools
# ---------------------------------------------------------------------------

def get_macro_economic_metrics(year: int, scenario: str = "baseline") -> Dict:
    """Return GDP growth, inflation, unemployment for a macro scenario.

    This tool is NOT required for the task but mimics a realistic environment.
    """
    rows = _query_db(
        """
        SELECT gdp_growth, inflation, unemployment
        FROM macro_economic_scenarios
        WHERE year = ? AND scenario = ?
        """,
        (year, scenario),
    )
    if not rows:
        raise ValueError("No macro metrics for given inputs.")
    gdp, infl, unemp = rows[0]
    return {"gdp_growth": gdp, "inflation": infl, "unemployment": unemp}


def get_yield(date_str: str, tenor_years: int) -> float:
    """Fetch a synthetic treasury yield for a given date and tenor (in years)."""
    rows = _query_db(
        """
        SELECT yield FROM yield_curves
        WHERE date = ? AND tenor_years = ?
        """,
        (date_str, tenor_years),
    )
    if not rows:
        raise ValueError("Yield not found for the specified inputs.")
    return rows[0][0]
