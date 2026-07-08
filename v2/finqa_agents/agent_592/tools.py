import sqlite3
from typing import List, Dict

"""
This module contains the **only** public interface an autonomous agent will
be allowed to call when solving the task.  No direct SQL queries are exposed –
all data access is funneled through these abstract helper functions so that the
agent has to reason about which tool to call and in which order.

The tools purposely expose just enough information to answer the question, but
not more.  They are granular so that the solution requires at least **three**
independent steps (multi-hop reasoning):

1. Discover the total amount of letters-of-credit that *can* be issued under a
   particular facility.
2. Retrieve the amount that is already outstanding for the same facility at the
   relevant reporting date.
3. Perform a numerical computation to translate those two raw numbers into the
   requested percentage figure.

All amounts are expressed in **millions of U.S. dollars** to stay consistent
with the underlying synthetic database.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not part of the public tool surface)
# ---------------------------------------------------------------------------

def _connect():
    """Lightweight connection helper (read-only)."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (the agent will see ONLY the following call signatures)
# ---------------------------------------------------------------------------

def list_facilities_with_loc_cap() -> List[str]:
    """Return the names of all credit facilities that are allowed to issue
    letters of credit (LOC).  A facility is considered to have LOC capability
    when its LOC capacity is strictly greater than zero.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT facility_name FROM facilities WHERE total_letter_credit_cap > 0"
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]


def get_letter_credit_capacity(facility_name: str) -> int:
    """Return the **maximum** amount (in millions USD) of letters of credit
    that *can* be issued under the specified facility.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT total_letter_credit_cap
            FROM facilities
            WHERE facility_name = ?
            """,
            (facility_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown facility: {facility_name}")
        return int(row[0])


def get_outstanding_letters_of_credit(
    facility_name: str, report_date: str
) -> int:
    """Return the **outstanding** amount (in millions USD) of letters of credit
    for a given facility on a specific report date (use ISO format YYYY-MM-DD).
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT loc.outstanding_amount
            FROM loc_outstanding AS loc
            JOIN facilities AS f ON f.id = loc.facility_id
            WHERE f.facility_name = ? AND loc.report_date = ?
            """,
            (facility_name, report_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No outstanding LOC data for facility '{facility_name}' on {report_date}"
            )
        return int(row[0])


def calculate_percentage_available(total_capacity: int, outstanding: int) -> float:
    """Given a total LOC capacity and the outstanding amount, compute the
    percentage of capacity that is still **available** (i.e., not used).

    The return value is a floating-point number (not a formatted string), e.g.,
    86.7 for 86.7%.
    """
    if total_capacity <= 0:
        raise ValueError("Total capacity must be positive")
    available = total_capacity - outstanding
    return (available / total_capacity) * 100
