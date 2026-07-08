import sqlite3
from typing import List, Tuple

"""
Augmented Tool Set for Airline‐Employment Scenario
=================================================
Each function acts as a *tool* that can be invoked by an agent.  Internally every
function queries the normalised SQLite database created by
`synthetic_db_generator_augmented.py` (default file name: `synthetic_finance.db`).
No direct SQL access is exposed – the agent must rely on these abstractions.

A handful of extra “aircraft fleet” tools are provided on purpose even though
that data is irrelevant for solving the target question.  Their presence makes
exploration harder and tests whether an agent can ignore red-herrings.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – open the DB in read-only mode so that tools cannot modify it
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH):
    """Return a read-only SQLite connection handle."""
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
#                          ↓   CORE EMPLOYMENT TOOLS   ↓
# ---------------------------------------------------------------------------

def list_employee_categories(include_noise: bool = False) -> List[str]:
    """Return all employee categories.

    Args:
        include_noise: If *True*, the result also contains categories that are
            *not* part of the official totals (interns, contractors, …).  The
            default *False* filters those out so that the returned list matches
            the numbers in the SEC filing.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        if include_noise:
            cur.execute("SELECT name FROM categories ORDER BY name;")
        else:
            cur.execute(
                """
                SELECT name FROM categories
                WHERE include_in_totals = 1
                ORDER BY name;
                """
            )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def list_divisions() -> List[str]:
    """Return the names of all operating divisions (e.g. *mainline operations*)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM divisions ORDER BY name;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_headcount(category: str, division: str) -> int:
    """Return the number of employees for *category* within *division*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ec.headcount
            FROM employee_counts AS ec
            JOIN categories  AS c ON ec.category_id = c.id
            JOIN divisions   AS d ON ec.division_id = d.id
            WHERE lower(c.name) = lower(?) AND lower(d.name) = lower(?)
            """,
            (category, division),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No head-count found for category '{category}' in division '{division}'."
        )
    return int(row[0])


def get_headcounts_for_category(category: str) -> List[Tuple[str, int]]:
    """Return a list of (division, headcount) pairs for *category*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT d.name, ec.headcount
            FROM employee_counts AS ec
            JOIN categories  AS c ON ec.category_id = c.id
            JOIN divisions   AS d ON ec.division_id = d.id
            WHERE lower(c.name) = lower(?)
            ORDER BY d.name;
            """,
            (category,),
        )
        rows = cur.fetchall()
    return [(r[0], int(r[1])) for r in rows]


def is_category_included(category: str) -> bool:
    """Return *True* if the category should be included in official totals."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT include_in_totals FROM categories WHERE lower(name) = lower(?);",
            (category,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{category}' not found.")
    return bool(row[0])


def get_division_total(division: str, include_noise: bool = False) -> int:
    """Return the *division-wide* employee total.

    Args:
        division: Name of the operating division.
        include_noise: If *True* the sum also counts interns/contractors etc.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        if include_noise:
            cur.execute(
                """
                SELECT SUM(ec.headcount)
                FROM employee_counts AS ec
                JOIN divisions AS d ON ec.division_id = d.id
                WHERE lower(d.name) = lower(?);
                """,
                (division,),
            )
        else:
            cur.execute(
                """
                SELECT SUM(ec.headcount)
                FROM employee_counts AS ec
                JOIN divisions   AS d ON ec.division_id = d.id
                JOIN categories  AS c ON ec.category_id = c.id
                WHERE lower(d.name) = lower(?) AND c.include_in_totals = 1;
                """,
                (division,),
            )
        row = cur.fetchone()
    return int(row[0] if row[0] is not None else 0)

# ---------------------------------------------------------------------------
#                          ↓      DISTRACTOR TOOLS      ↓
# ---------------------------------------------------------------------------

def list_aircraft_types() -> List[str]:
    """Return all aircraft types operated by the airline (irrelevant for HR data)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT aircraft_type FROM aircraft_fleet ORDER BY aircraft_type;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_units_for_aircraft(aircraft_type: str) -> int:
    """Return how many units of a particular aircraft type are in the fleet."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT units FROM aircraft_fleet WHERE lower(aircraft_type) = lower(?);",
            (aircraft_type,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Aircraft type '{aircraft_type}' not found in fleet database.")
    return int(row[0])

# ---------------------------------------------------------------------------
# Re-export everything an agent should see
# ---------------------------------------------------------------------------

__all__ = [
    "list_employee_categories",
    "list_divisions",
    "get_headcount",
    "get_headcounts_for_category",
    "is_category_included",
    "get_division_total",
    # distractors below
    "list_aircraft_types",
    "get_units_for_aircraft",
]