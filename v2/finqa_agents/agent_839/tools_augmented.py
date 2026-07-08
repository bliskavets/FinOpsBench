"""tools_augmented.py

A richer tool-set built on top of the *augmented* synthetic_finance.db schema.
The tools are intentionally granular so that the correct reasoning chain spans
several hops:

1. Discover the *default* repayment schedule.
2. Resolve its internal numeric identifier.
3. Retrieve principal repayment amounts for the two years in question.
4. Compare those numbers.
5. Translate the comparison into the requested yes/no answer.

Additional helper / distraction tooling is provided so that an agent must pick
an appropriate sequence of calls.
"""

import sqlite3
from typing import List, Tuple, Literal

DB_PATH = "synthetic_finance.db"

# --------------------------------------------------------------------------------------
# Core lookup helpers
# --------------------------------------------------------------------------------------

def list_schedules() -> List[str]:
    """Return a list with the names of every repayment schedule in the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM schedules ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_default_schedule_name() -> str:
    """Return the *name* of the schedule flagged as the default one."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM schedules WHERE is_default = 1 LIMIT 1")
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise RuntimeError("No default schedule found in the database.")
    return row[0]


def get_schedule_id(schedule_name: str) -> int:
    """Translate a schedule name into its internal numeric identifier (id)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id FROM schedules WHERE name = ?", (schedule_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Schedule '{schedule_name}' not found.")
    return row[0]


def get_repayment_amount(schedule_id: int, year: str) -> int:
    """Return the repayment amount (whole dollars) for a given schedule & year."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
          FROM repayments
         WHERE schedule_id = ? AND year = ?
        """,
        (schedule_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No repayment record for schedule_id={schedule_id!r}, year={year!r}."
        )
    return row[0]

# --------------------------------------------------------------------------------------
# Generic arithmetic helpers (unchanged from the basic tool set)
# --------------------------------------------------------------------------------------

def compare_numbers(num1: int, num2: int) -> Literal["first_greater", "second_greater", "equal"]:
    """Compare two integers and return a symbolic label."""
    if num1 > num2:
        return "first_greater"
    if num2 > num1:
        return "second_greater"
    return "equal"


def convert_comparison_to_yes_no(comparison: str) -> str:
    """Translate a symbolic comparison into a yes/no string for the final answer."""
    return "yes" if comparison == "first_greater" else "no"

# --------------------------------------------------------------------------------------
# Distraction helper
# --------------------------------------------------------------------------------------

def get_credit_rating(agency: str) -> Tuple[str, str]:
    """Return (<rating>, <outlook>) for the specified rating agency. Not required
    to solve the main task, but included as plausible auxiliary information."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT rating, outlook FROM credit_ratings WHERE agency = ? LIMIT 1", (agency,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Rating agency '{agency}' not found.")
    return row  # tuple (rating, outlook)
