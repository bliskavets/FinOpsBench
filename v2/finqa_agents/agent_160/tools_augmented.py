"""tools_augmented.py
A richer toolset built on top of the augmented synthetic_finance.db database.
These helpers intentionally expose only *partial* information so that the agent
must chain several calls to solve the task (e.g. map component-name ➜ id ➜
amount, then combine figures and compute percentages).  A handful of distractor
utilities are also included.
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _connect():
    """Return a sqlite3.Connection to the augmented synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' does not exist. Run the generator first."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Core tools that are relevant (but not *single-step*) for the task
# ---------------------------------------------------------------------------

def get_net_revenue(year: int) -> float:
    """Return the company net revenue (in millions) for a particular fiscal year."""
    with _connect() as cx:
        cur = cx.execute("SELECT amount FROM net_revenue_yearly WHERE year = ?;", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net revenue data for {year}.")
        return row[0]

def get_variance_component_id(component_name: str) -> int:
    """Map a variance-component *name* to its internal numeric id (case-insensitive)."""
    with _connect() as cx:
        cur = cx.execute(
            "SELECT id FROM variance_components WHERE lower(name) = ?;",
            (component_name.lower(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Component '{component_name}' not found.")
        return row[0]

def get_variance_amount_by_id(component_id: int, start_year: int, end_year: int) -> float:
    """Return the variance amount (in millions) for *component_id* between two years."""
    with _connect() as cx:
        cur = cx.execute(
            """
            SELECT amount
            FROM variance_amounts
            WHERE component_id = ?
              AND period_start_year = ?
              AND period_end_year   = ?;
            """,
            (component_id, start_year, end_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No variance amount recorded for id {component_id} between {start_year}-{end_year}."
            )
        return row[0]

# Simple math helpers -------------------------------------------------------

def compute_difference(later_value: float, earlier_value: float) -> float:
    """Return *later_value – earlier_value*."""
    return later_value - earlier_value

def compute_percentage(part: float, whole: float) -> float:
    """Return what percentage `part` is of `whole` (0-100)."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with divisor 0.")
    return (part / whole) * 100.0

# ---------------------------------------------------------------------------
# Additional / distracting tools (not necessary for the correct path)
# ---------------------------------------------------------------------------

def list_all_variance_components() -> List[str]:
    """Return a list of *names* of every variance component in the DB."""
    with _connect() as cx:
        cur = cx.execute("SELECT name FROM variance_components ORDER BY name;")
        return [row[0] for row in cur.fetchall()]

def get_revenue_breakdown(year: int) -> List[Tuple[str, float]]:
    """Return (source, amount) pairs for revenue_sources in *year* (pure distraction)."""
    with _connect() as cx:
        cur = cx.execute(
            "SELECT source, amount FROM revenue_sources WHERE year = ?;", (year,)
        )
        return cur.fetchall()

def get_department_total_expense(year: int) -> float:
    """Return summed expenses across *all* departments for a given year (irrelevant)."""
    with _connect() as cx:
        cur = cx.execute(
            "SELECT SUM(expense) FROM department_expenses WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        return row[0] if row and row[0] is not None else 0.0

def get_component_variances_for_period(start_year: int, end_year: int) -> List[Tuple[str, float]]:
    """Convenience function that returns (component_name, amount) for all components between two years."""
    with _connect() as cx:
        cur = cx.execute(
            """
            SELECT vc.name, va.amount
            FROM variance_amounts va
            JOIN variance_components vc ON vc.id = va.component_id
            WHERE va.period_start_year = ? AND va.period_end_year = ?;
            """,
            (start_year, end_year),
        )
        return cur.fetchall()
