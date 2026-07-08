import sqlite3
from typing import List, Tuple, Optional, Dict

"""
This module exposes a collection of TOOL FUNCTIONS that an LLM agent can invoke
in order to retrieve information from the *augmented* synthetic finance
 database (``synthetic_finance.db``) produced by
``synthetic_db_generator_augmented.py``.

The set purposefully contains:
    • A compact subset of functions that are strictly required to reach the
      answer in **multiple hops**.
    • A handful of auxiliary / red-herring utilities whose results are *not*
      necessary, but are realistic and may lure a naïve policy into detours.

All interaction with SQLite is hidden behind small, well-documented helper
wrappers so that the agent never executes arbitrary SQL.
"""

DB_PATH = "synthetic_finance.db"  # Name of the on-disk database file

# ---------------------------------------------------------------------------
# Internal low-level helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SQL query against the DB and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# ESSENTIAL TOOLS (needed for the canonical solution path)
# ---------------------------------------------------------------------------

def get_schedule_id_by_description(description: str) -> Optional[int]:
    """
    Return the *schedule_id* that matches the provided textual *description*
    (case-insensitive).  Each disclosure (e.g. "Capital Lease Obligations") has
    a unique ID used as the foreign-key in related tables.

    Parameters
    ----------
    description : str
        Human-readable name of the payment schedule.

    Returns
    -------
    Optional[int]
        The integer ID of the schedule, or ``None`` if it cannot be found.
    """
    rows = _query_db(
        "SELECT schedule_id FROM schedules WHERE lower(description)=lower(?) LIMIT 1;",
        (description,)
    )
    return rows[0][0] if rows else None


def get_payment_amount(schedule_id: int, year_label: str) -> Optional[int]:
    """
    Retrieve the amount (in thousands of USD) for *year_label* inside the
    payment schedule identified by *schedule_id*.
    """
    rows = _query_db(
        """
        SELECT amount FROM payment_schedule
        WHERE schedule_id=? AND lower(year_label)=lower(?) LIMIT 1;
        """,
        (schedule_id, year_label),
    )
    return rows[0][0] if rows else None


def get_summary_amount(schedule_id: int, summary_label: str) -> Optional[int]:
    """Fetch the amount tied to *summary_label* for a given schedule."""
    rows = _query_db(
        """
        SELECT amount FROM payment_summaries
        WHERE schedule_id=? AND lower(summary_label)=lower(?) LIMIT 1;
        """,
        (schedule_id, summary_label),
    )
    return rows[0][0] if rows else None

# ---------------------------------------------------------------------------
# AUXILIARY / DISTRACTION TOOLS  (not required to solve the task)
# ---------------------------------------------------------------------------

def list_all_schedule_descriptions() -> List[str]:
    """Return the textual description of every schedule in the DB."""
    rows = _query_db("SELECT description FROM schedules ORDER BY schedule_id;")
    return [r[0] for r in rows]


def list_year_labels_for_schedule(schedule_id: int) -> List[str]:
    """List all distinct year (bucket) labels stored for the given schedule."""
    rows = _query_db(
        "SELECT DISTINCT year_label FROM payment_schedule WHERE schedule_id=? ORDER BY id;",
        (schedule_id,),
    )
    return [r[0] for r in rows]


def get_all_payments_for_schedule(schedule_id: int) -> List[Tuple[str, int]]:
    """Return *every* (year_label, amount) pair for a schedule."""
    return _query_db(
        "SELECT year_label, amount FROM payment_schedule WHERE schedule_id=? ORDER BY id;",
        (schedule_id,),
    )


def get_lease_asset_snapshot() -> List[Dict]:
    """Return a list of pseudo-random lease assets (purely noise)."""
    rows = _query_db(
        "SELECT asset_name, cost_basis, accumulated_depr FROM lease_assets LIMIT 25;"
    )
    return [
        {
            "asset_name": r[0],
            "cost_basis": r[1],
            "accumulated_depr": r[2],
        }
        for r in rows
    ]


__all__ = [
    # Essential
    "get_schedule_id_by_description",
    "get_payment_amount",
    "get_summary_amount",
    # Extras
    "list_all_schedule_descriptions",
    "list_year_labels_for_schedule",
    "get_all_payments_for_schedule",
    "get_lease_asset_snapshot",
]
