import os
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# tools.py – High-level helper functions that an agent can call.
# ---------------------------------------------------------------------------
# The raw SQLite database is **not** exposed.  Each function below is an
# abstraction that hides SQL details from the agent and provides a single,
# well-defined piece of information.  Combining several of these tools is
# sufficient (but not always trivial) to solve the target question.
# ---------------------------------------------------------------------------

# Location of the SQLite database (can be overridden by env-var if necessary)
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ─────────────────────────────────────────────────────────────────────────────
# Basic data-access tools
# ─────────────────────────────────────────────────────────────────────────────

def get_project_cost(project_name: str, year: int) -> float:
    """Return the R&D cost (in millions of USD) recorded for *project_name* in
    the specified *year*.

    If the combination is not present in the database the function raises
    ``ValueError``.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cost_millions
        FROM   research_development_costs
        WHERE  LOWER(project_name) = LOWER(?)
          AND  year = ?;
        """,
        (project_name, year),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No cost data for project '{project_name}' in {year}.")
    return float(row[0])


def list_all_projects() -> List[str]:
    """Return a list with the names of all projects that have any cost data
    recorded in the database.  Helpful for discovery and validation steps.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT project_name FROM research_development_costs;")
    projects = [row[0] for row in cur.fetchall()]
    conn.close()
    return projects

# ─────────────────────────────────────────────────────────────────────────────
# Analytical helper (kept separate from raw data to require multi-hop plans)
# ─────────────────────────────────────────────────────────────────────────────

def compute_percentage_change(previous_value: float, current_value: float) -> str:
    """Given two numeric values, compute the percentage change from
    *previous_value* to *current_value* and return it as a string rounded to
    the nearest integer with a trailing percent sign (e.g. "73%").
    """
    if previous_value == 0:
        raise ValueError("Cannot compute percentage change when previous value is zero.")
    pct = (current_value - previous_value) / previous_value * 100
    return f"{round(pct)}%"