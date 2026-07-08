"""tools_augmented.py
A richer collection of helper functions ("tools") that expose **selected**
information from the augmented synthetic finance database to an agent.
Each public function is intended to be used as a *tool* by an agentic LLM –
the functions are deliberately simple and targeted so that an agent will need
multiple calls (reasoning hops) to obtain and aggregate the facts required for
answering typical questions.

IMPORTANT
---------
* None of the tools allows unrestricted SQL.  All interaction with the
  underlying SQLite database is performed via strongly-typed helper queries.
* The path to the database is expected to be `synthetic_finance.db` located in
  the current working directory (created beforehand by
  `synthetic_db_generator_augmented.py`).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Dict

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _fetch_all(query: str, params: Tuple | List | Dict | tuple = ()) -> list:
    """Utility: execute `query` (read-only) and return *all* rows as tuples."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at '{_DB_PATH}', but the file was not found. "
            "Make sure to run the DB generator first."
        )
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row  # Allow name-based access if needed
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are meant to be visible to an agent
# ---------------------------------------------------------------------------


def list_events_for_year(year: int) -> List[Tuple[str, str]]:
    """Return a list of `(project_name, event_type)` tuples for **all** project
    events that happened in the specified *calendar* year.  The function makes
    *no* filtering on the type of event – that is up to the agent.
    """
    rows = _fetch_all(
        """
        SELECT p.name, pe.event_type
        FROM project_events pe
        JOIN projects p ON p.id = pe.project_id
        WHERE pe.event_year = ?
        """,
        (year,),
    )
    return [(r["name"], r["event_type"]) for r in rows]


def get_projects_by_event(event_type: str, year: int) -> List[str]:
    """Return *project names* that had a specific `event_type` (e.g. "acquired",
    "commenced") in the given `year` (exact, case-insensitive match)."""
    rows = _fetch_all(
        """
        SELECT p.name
        FROM project_events pe
        JOIN projects p ON p.id = pe.project_id
        WHERE lower(pe.event_type) = lower(?)
          AND pe.event_year = ?
        """,
        (event_type, year),
    )
    return [r["name"] for r in rows]


def get_project_capacity(project_name: str, record_year: Optional[int] = None) -> int:
    """Return the *gross* capacity (MW) of a `project_name`.

    If `record_year` is provided, the capacity record for that exact year is
    returned.  If it is *None* (default), the most recent capacity value that
    is **not in the future** (i.e., `record_year <= current_year_in_db`) is
    selected.
    """
    if record_year is None:
        rows = _fetch_all(
            """
            SELECT c.capacity_mw
            FROM capacities c
            JOIN projects p ON p.id = c.project_id
            WHERE lower(p.name) = lower(?)
            ORDER BY c.record_year DESC
            LIMIT 1
            """,
            (project_name,),
        )
    else:
        rows = _fetch_all(
            """
            SELECT c.capacity_mw
            FROM capacities c
            JOIN projects p ON p.id = c.project_id
            WHERE lower(p.name) = lower(?)
              AND c.record_year = ?
            """,
            (project_name, record_year),
        )
    if not rows:
        raise ValueError(
            f"Capacity information for project '{project_name}' (year={record_year}) not found."
        )
    return int(rows[0][0])


def get_project_country(project_name: str) -> str:
    """Return the *country* where the project is located."""
    rows = _fetch_all(
        """
        SELECT l.country
        FROM projects p
        JOIN locations l ON l.id = p.location_id
        WHERE lower(p.name) = lower(?)
        """,
        (project_name,),
    )
    if not rows:
        raise ValueError(f"Project '{project_name}' not found in DB.")
    return rows[0][0]


# ---------------------------------------------------------------------------
# Convenience tools that *combine* low-level information
# (They are optional but may help an agent; still at least two hops are needed.)
# ---------------------------------------------------------------------------


def get_projects_acquired_or_commenced(year: int) -> List[str]:
    """Return a combined list of projects that were either *acquired* **or**
    *commenced* commercial operations during the specified year."""
    acquired = set(get_projects_by_event("acquired", year))
    commenced = set(get_projects_by_event("commenced", year))
    return sorted(acquired.union(commenced))


def get_total_capacity(project_names: List[str], record_year: Optional[int] = None) -> int:
    """Utility tool that sums the capacity (MW) of multiple projects.

    Even though this aggregates data, the agent still has to: 1) figure out the
    relevant `project_names`, 2) call this tool, and 3) do its own maths for
    shares/percentages (the tool does *not* calculate percentages).
    """
    total = 0
    for pname in project_names:
        total += get_project_capacity(pname, record_year)
    return total

# ---------------------------------------------------------------------------
# The exported symbol list (`__all__`) tells the agent-runner which functions
# are intended as tools.
# ---------------------------------------------------------------------------

__all__ = [
    "list_events_for_year",
    "get_projects_by_event",
    "get_projects_acquired_or_commenced",
    "get_project_capacity",
    "get_project_country",
    "get_total_capacity",
]
