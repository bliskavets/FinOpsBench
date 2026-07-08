"""tools_augmented.py
A richer toolbox built on top of the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The emphasis here is to **require at least two hops** for an agent to obtain the
answer.  The agent must first discover the relevant *schedule_id* and then work
with year-level figures within that schedule.  Several extra, non-essential
functions are included to increase the branching factor and make tool-choice
reasoning more challenging.
"""

import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"  # Expected default location of the DB created by the generator

############################
# Internal helper routines #
############################

def _get_connection():
    """Return a **read-only** SQLite connection (fall back to RW if RO URI not supported)."""
    try:
        return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(_DB_PATH)

#################################
# ---------- TOOLS -------------#
#################################

# 1. Schedule discovery helpers

def list_all_schedules() -> List[Tuple[int, str]]:
    """
    Return a list of all available schedules.

    Output example (list of tuples):
        [(1, "Operating lease receipts schedule (non-cancelable) as of 2006-12-31"),
         (2, "Capital lease receipts schedule as of 2006-12-31"),
         ... ]
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT schedule_id, description FROM schedule_summary ORDER BY schedule_id")
    rows = cur.fetchall()
    conn.close()
    return rows

def find_schedules_by_keyword(keyword: str) -> List[int]:
    """
    Search schedule descriptions for a *case-insensitive* keyword and return
    matching schedule IDs.  Useful when the agent knows a phrase like
    "operating lease" but not the specific ID.
    """
    pattern = f"%{keyword.lower()}%"
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT schedule_id FROM schedule_summary
        WHERE LOWER(description) LIKE ?
        ORDER BY schedule_id
        """,
        (pattern,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows

# 2. Year-level amount retrieval

def get_amount_for_year(schedule_id: int, year_label: str) -> int:
    """
    Retrieve the amount (in thousands of USD) for a given *schedule_id* and
    *year_label* (e.g., "2007", "thereafter", "total").  Raises ValueError if the
    pair does not exist.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_thousands FROM schedule_year_breakdown
        WHERE schedule_id = ? AND year_label = ? LIMIT 1
        """,
        (schedule_id, year_label),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No entry found for schedule_id={schedule_id} & year_label='{year_label}'."
        )
    return row[0]


def list_year_labels(schedule_id: int) -> List[str]:
    """Return the list of year labels available for a specific schedule."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT year_label FROM schedule_year_breakdown WHERE schedule_id = ? ORDER BY id",
        (schedule_id,),
    )
    labels = [r[0] for r in cur.fetchall()]
    conn.close()
    return labels

# 3. Misc / distraction helpers

def get_schedule_currency(schedule_id: int) -> str:
    """
    Return the ISO currency code (e.g., "USD", "EUR") associated with the schedule.
    Not needed to answer the target question but might appear attractive.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT currency_code FROM schedule_currency WHERE schedule_id = ? LIMIT 1",
        (schedule_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Currency information missing for schedule_id={schedule_id}.")
    return row[0]

# 4. Generic math utility

def compute_percentage(numerator: int, denominator: int, decimal_places: int = 1) -> str:
    """
    Compute `numerator / denominator * 100`, rounded half-up to the requested
    number of decimal places, and append a trailing "%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")

    quant = "0." + ("0" * (decimal_places - 1)) + "1"  # e.g., 1 dp => "0.1"
    pct = (
        Decimal(numerator) / Decimal(denominator) * Decimal(100)
    ).quantize(Decimal(quant), rounding=ROUND_HALF_UP)
    return f"{pct}%"
