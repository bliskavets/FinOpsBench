import sqlite3
from typing import List, Tuple, Dict

# Path to the SQLite DB that ``synthetic_db_generator_augmented.py`` writes.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities (not exposed as tools, internal use only)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Lightweight helper around SQLite execution that always closes the
    connection. It is *not* a user facing tool – it is used internally by the
    tool wrappers below.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# TOOL 1 ---------------------------------------------------------------------

def list_fiscal_years() -> List[int]:
    """
    Return a sorted list of fiscal years that are present in the database.
    This is handy when you do not know a-priori which years are available and
    need to explore before selecting the right ones.
    """
    rows = _run_query("SELECT year FROM fiscal_years ORDER BY year")
    return [row[0] for row in rows]

# ---------------------------------------------------------------------------
# TOOL 2 ---------------------------------------------------------------------

def get_component_amount(year: int, component: str) -> float:
    """
    Fetch the amount (in millions of USD) for a given *component* of the
    unrecognized tax-benefit roll-forward for a specified fiscal year.

    Examples of valid components include (but are not limited to):
      • "beginning_balance"
      • "ending_balance"        ← what we ultimately need
      • "gross_increases_prior"
      • "settlements"

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2007).
    component : str
        The component name (case insensitive).
    """
    rows = _run_query(
        """
        SELECT t.amount_millions
        FROM tax_benefit_components t
        JOIN fiscal_years f ON f.id = t.fiscal_year_id
        WHERE f.year = ?
          AND LOWER(t.component) = LOWER(?)
        """,
        (year, component),
    )
    if not rows:
        raise ValueError(
            f"No entry found for component '{component}' in fiscal year {year}."
        )
    # In this schema there is at most one matching row, but we still grab index 0.
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# TOOL 3 ---------------------------------------------------------------------

def compute_difference(start_balance: float, end_balance: float) -> float:
    """
    Compute the net change between two balances.

    The calculation is performed as:
        net_change = end_balance − start_balance

    A *positive* value means the balance increased, whereas a *negative* value
    indicates a decrease.
    """
    return end_balance - start_balance

# ---------------------------------------------------------------------------
# TOOL 4 ---------------------------------------------------------------------

def get_all_components(year: int) -> Dict[str, float]:
    """
    Return a dictionary that maps *all* component names to their respective
    amounts (in millions) for the given fiscal year.

    This provides a broader view but may include many items that are irrelevant
    for a particular task, forcing the user to pick the right one.
    """
    rows = _run_query(
        """
        SELECT component, amount_millions
        FROM tax_benefit_components t
        JOIN fiscal_years f ON f.id = t.fiscal_year_id
        WHERE f.year = ?
        """,
        (year,),
    )
    return {component: float(amount) for component, amount in rows}

# ---------------------------------------------------------------------------
# Distractor tools -----------------------------------------------------------
# These are perfectly valid tools but they are *not* needed to answer the core
# question. Their presence increases the branching factor for the agent.
# ---------------------------------------------------------------------------

def get_interest_expense(year: int) -> float:
    """Return the interest expense related to unrecognized tax benefits for a
    given year (in millions). *Not needed for the net-change question.*"""
    rows = _run_query(
        """
        SELECT interest_expense_millions
        FROM interest_penalties i
        JOIN fiscal_years f ON f.id = i.fiscal_year_id
        WHERE f.year = ?
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"No interest data for fiscal year {year}.")
    return float(rows[0][0])


def get_total_tax_adjustments(year: int) -> float:
    """Return the *sum* of miscellaneous tax adjustments for the given year.
    This is a red-herring: knowing it does not help with the requested net
    change, but an unaware agent might think it does.
    """
    rows = _run_query(
        """
        SELECT COALESCE(SUM(adjustment_millions), 0)
        FROM tax_adjustments ta
        JOIN fiscal_years f ON f.id = ta.fiscal_year_id
        WHERE f.year = ?
        """,
        (year,),
    )
    return float(rows[0][0])
