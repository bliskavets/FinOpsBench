import os
import sqlite3
from typing import List, Tuple, Optional

"""-------------------------------------------------------------------------
Augmented Tool Set for the Synthetic Finance Environment
-------------------------------------------------------------------------
These helper functions expose a *limited* and *abstracted* interface to the
underlying SQLite database that was produced by
`synthetic_db_generator_augmented.py`.

* No raw SQL should be required by an agent – every function performs an
  explicit, narrowly-scoped query and returns the results as ordinary Python
  data structures.
* All connections are opened read-only and closed immediately after use to
  minimise side-effects and resource contention.
* The default database location can be overridden by setting the environment
  variable `SYNTHETIC_FINANCE_DB` **or** by supplying the `db_path` keyword to
  any public function.
-------------------------------------------------------------------------"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_DEFAULT_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _ro_connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a **read-only** SQLite connection.

    The `immutable=1` query parameter (available in modern SQLite builds)
    protects the file from accidental writes during tool execution.
    """
    path = db_path or _DB_DEFAULT_PATH
    return sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

# 1)  ────────────────────────────────────────────────────────────────────
#     Discover what debt-maturity schedules exist in the database.
# ----------------------------------------------------------------------

def list_debt_maturity_schedules(db_path: Optional[str] = None) -> List[Tuple[int, str]]:
    """Return *all* maturity schedules that the database knows about.

    Each schedule is returned as a tuple `(schedule_id, description)`.
    No guarantee is made about ordering.
    """
    conn = _ro_connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT schedule_id, description FROM debt_maturity_schedule")
        return cursor.fetchall()
    finally:
        conn.close()


# 2)  ────────────────────────────────────────────────────────────────────
#     For a given schedule, list every year for which a maturity row exists.
# ----------------------------------------------------------------------

def list_maturity_years(schedule_id: int, db_path: Optional[str] = None) -> List[int]:
    """Return the set of calendar years recorded under *schedule_id*."""
    conn = _ro_connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM maturity_entry WHERE schedule_id = ?", (schedule_id,)
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


# 3)  ────────────────────────────────────────────────────────────────────
#     Retrieve a single (year, amount) observation.
# ----------------------------------------------------------------------

def get_maturity_amount(schedule_id: int, year: int, db_path: Optional[str] = None) -> int:
    """Return the amount (in thousands of USD) maturing in *year* for the
    specified schedule.

    Raises
    ------
    KeyError – if no such (schedule, year) pair exists.
    """
    conn = _ro_connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM maturity_entry WHERE schedule_id = ? AND year = ?",
            (schedule_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(
                f"No maturity information for schedule {schedule_id} in year {year}."
            )
        return row[0]
    finally:
        conn.close()


# 4)  ────────────────────────────────────────────────────────────────────
#     Distraction helpers (not required to solve the task but available).
# ----------------------------------------------------------------------

def list_bond_issues(db_path: Optional[str] = None) -> List[Tuple[str, str, int]]:
    """Return a list of all bond issues (name, issuer, face_value)."""
    conn = _ro_connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT bond_name, issuer, face_value FROM bond_issue")
        return cur.fetchall()
    finally:
        conn.close()


def get_cash_flow_projection(year: int, scenario: str = "base", db_path: Optional[str] = None) -> float:
    """Return the projected cash-flow for a *year* under the chosen *scenario*.

    Provided purely for additional colour; unneeded for the primary task.
    """
    conn = _ro_connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT projected_cf FROM cash_flow_projection WHERE year = ? AND scenario = ?",
            (year, scenario),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"No projection for year {year} / scenario '{scenario}'.")
        return row[0]
    finally:
        conn.close()