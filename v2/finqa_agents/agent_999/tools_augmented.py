import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # Assumed location of the augmented DB


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    # The URI flag keeps the DB read-only so tools cannot corrupt state.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Core information-retrieval tools (needed to solve the task)
# ---------------------------------------------------------------------------

def list_plans_approved_by_security_holders() -> List[str]:
    """Return textual names of all equity compensation plans that were
    approved by security holders (irrespective of fiscal year)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT plan_name
        FROM plans
        WHERE approved_by_security_holders = 1;
        """
    )
    plans = [row[0] for row in cur.fetchall()]
    conn.close()
    return plans


def get_outstanding_for_plan_year(plan_name: str, fiscal_year: int) -> int:
    """Return the number of securities *to be issued upon exercise* (outstanding)
    for a given plan in the specified fiscal year."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT pm.metric_value
        FROM plan_metrics AS pm
        JOIN plans AS p ON p.plan_id = pm.plan_id
        WHERE LOWER(p.plan_name) = LOWER(?)
          AND pm.fiscal_year = ?
          AND pm.metric_type = 'outstanding'
        LIMIT 1;
        """,
        (plan_name, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Outstanding metric not found for plan '{plan_name}' in year {fiscal_year}.")
    return int(row[0])


def get_remaining_for_plan_year(plan_name: str, fiscal_year: int) -> int:
    """Return the number of securities *remaining available for future issuance*
    for a given plan in the specified fiscal year."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT pm.metric_value
        FROM plan_metrics AS pm
        JOIN plans AS p ON p.plan_id = pm.plan_id
        WHERE LOWER(p.plan_name) = LOWER(?)
          AND pm.fiscal_year = ?
          AND pm.metric_type = 'remaining'
        LIMIT 1;
        """,
        (plan_name, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Remaining metric not found for plan '{plan_name}' in year {fiscal_year}.")
    return int(row[0])


def compute_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Utility tool that returns `part / whole` expressed as a percentage string
    rounded to the requested number of decimal places (default = 1).

    Example: compute_percentage(2, 5) -> "40.0%"."""
    if whole == 0:
        raise ZeroDivisionError("The 'whole' argument must be non-zero.")
    pct = part / whole * 100
    format_str = f"{{:.{decimals}f}}%"
    return format_str.format(pct)


# ---------------------------------------------------------------------------
# Auxiliary / potentially distracting tools (NOT required for the correct
# answer but exposed to the agent to increase search complexity)
# ---------------------------------------------------------------------------

def get_weighted_average_exercise_price(plan_name: str, fiscal_year: int) -> Optional[float]:
    """Return the weighted-average exercise price for the given plan and fiscal
    year, if available.  Some plans/years do not have a price (returns None)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT pp.weighted_avg_price
        FROM plan_prices AS pp
        JOIN plans AS p ON p.plan_id = pp.plan_id
        WHERE LOWER(p.plan_name) = LOWER(?)
          AND pp.fiscal_year = ?
        LIMIT 1;
        """,
        (plan_name, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def list_metric_types() -> List[str]:
    """Return the unique metric types stored in the database (e.g., 'outstanding',
    'remaining').  Purely informational; not required for the main task."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT metric_type FROM plan_metrics;")
    types = [row[0] for row in cur.fetchall()]
    conn.close()
    return types


def list_fiscal_years_for_plan(plan_name: str) -> List[int]:
    """Return every fiscal year for which the specified plan has metric data
    recorded.  This can mislead agents to pick the wrong year if they do not
    cross-reference the scenario description."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT pm.fiscal_year
        FROM plan_metrics AS pm
        JOIN plans AS p ON p.plan_id = pm.plan_id
        WHERE LOWER(p.plan_name) = LOWER(?)
        ORDER BY pm.fiscal_year;
        """,
        (plan_name,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years