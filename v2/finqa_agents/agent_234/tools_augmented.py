import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

"""
A richer set of tools that interact with the **augmented** synthetic database
(`synthetic_finance.db`).  The functions are intentionally split so that an
agent will normally require multiple sequential calls to arrive at the
information needed to answer the target question.

Only a subset of these tools is actually required to get to the answer; the
rest are provided as plausible distractions so that the environment is more
challenging for tool-calling agents.
"""

###############################################################################
# Internal helpers
###############################################################################

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection():
    return sqlite3.connect(_DB_PATH)

###############################################################################
# Core (useful) tools
###############################################################################

def list_available_scenarios() -> List[str]:
    """Return the string `name` of every scenario stored in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM scenarios ORDER BY year")
        return [row[0] for row in cur.fetchall()]


def get_scenario_name_by_year(year: int) -> Optional[str]:
    """Return the scenario *name* that corresponds to the given calendar year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM scenarios WHERE year = ?", (year,))
        row = cur.fetchone()
    return row[0] if row else None


def list_assumptions_for_scenario(scenario_name: str) -> List[str]:
    """
    Return all assumption *descriptions* that were stress-tested under the given
    scenario.
    """
    query = (
        """
        SELECT a.description
        FROM impacts   i
        JOIN scenarios s ON s.id = i.scenario_id
        JOIN assumptions a ON a.id = i.assumption_id
        WHERE s.name = ?
        ORDER BY a.description
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (scenario_name,))
        return [row[0] for row in cur.fetchall()]


def get_impact_on_pension_expense(scenario_name: str, assumption_description: str) -> Optional[float]:
    """
    For the provided *scenario* and *assumption* (exact description), return the
    associated `impact_millions` value.  If the combination is not found,
    return ``None``.
    """
    query = (
        """
        SELECT i.impact_millions
        FROM impacts   i
        JOIN scenarios s ON s.id = i.scenario_id
        JOIN assumptions a ON a.id = i.assumption_id
        WHERE s.name = ? AND a.description = ?
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (scenario_name, assumption_description))
        row = cur.fetchone()
    return row[0] if row else None

###############################################################################
# Supplementary / potentially distracting tools
###############################################################################

def list_all_pronouncements() -> List[Tuple[str, str, int]]:
    """Return tuples of (code, description, issue_year) for every accounting pronouncement."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code, description, issue_year FROM pronouncements ORDER BY issue_year")
        return cur.fetchall()


def get_employee_salary(name: str) -> Optional[float]:
    """Fetch the salary of a single employee by exact *name*.  Returns ``None`` if not found."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT salary FROM employees WHERE name = ?", (name,))
        row = cur.fetchone()
    return row[0] if row else None


def get_market_close(index_name: str, date: str) -> Optional[float]:
    """
    Retrieve the closing value for a given market index (e.g. "S&P 500") on a
    particular ISO date string (YYYY-MM-DD). Returns ``None`` if no entry is
    present.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT close_value FROM market_indices WHERE index_name = ? AND date = ?",
            (index_name, date),
        )
        row = cur.fetchone()
    return row[0] if row else None
