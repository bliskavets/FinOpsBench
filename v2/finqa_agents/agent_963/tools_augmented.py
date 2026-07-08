import os
import sqlite3
from typing import List, Optional, Dict, Any

"""
This module exposes a higher-level, human-readable toolbox that hides the raw SQL
schema of the augmented synthetic finance database.  The toolbox is intentionally
larger than what is strictly required to answer the target question so that an
agent has to identify the truly useful tools on its own.

Each tool is a standalone Python function accompanied by a docstring that
explains—in natural language—what the tool does and what arguments it expects.
The agent framework (e.g., smol-agents) can introspect the docstring to decide
when and how to call the tool.
"""

# ---------------------------------------------------------------------------
# INTERNAL HELPERS (not exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic DB (raises if absent)."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Run the synthetic DB generator first."
        )
    # read-only URI so that agents cannot mutate the DB even if they tried
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# CORE TOOLS (relevant to the question but *not* obviously so)
# ---------------------------------------------------------------------------

def find_year_id(year_label: str) -> Optional[int]:
    """Return the internal numeric identifier for the given year label.

    The database stores long-term-debt maturity rows in a star-schema fashion
    where year labels live in a dimension table (`debt_years`).  To access any
    maturity amounts you first need to translate a human-readable label such as
    "2024 and thereafter" into its numeric `year_id`.  If the label does not
    exist, returns `None`.
    """
    conn = _get_conn()
    try:
        cur = conn.execute(
            "SELECT id FROM debt_years WHERE year_label = ?;", (year_label,)
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_maturity_amount_for_yearsegment(year_id: int, segment: str = "scheduled") -> Optional[int]:
    """Retrieve the maturity amount (in thousands) for a specific `year_id` and `segment`.

    Parameters
    ----------
    year_id : int
        The numeric ID obtained via `find_year_id`.
    segment : str, default "scheduled"
        The maturity‐schedule segment.  The scenario describes the *scheduled*
        maturities, but the database also contains "projected" and
        "stress_test" numbers as potential distractors.
    """
    conn = _get_conn()
    try:
        cur = conn.execute(
            """
            SELECT amount_thousands
            FROM debt_maturities
            WHERE year_id = ? AND segment = ?;
            """,
            (year_id, segment),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_segments_for_year(year_id: int) -> List[str]:
    """List all maturity-schedule segment names available for the specified `year_id`."""
    conn = _get_conn()
    try:
        cur = conn.execute(
            "SELECT DISTINCT segment FROM debt_maturities WHERE year_id = ?;", (year_id,)
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# AUXILIARY / DISTRACTOR TOOLS (not needed for the correct answer)
# ---------------------------------------------------------------------------

def list_all_year_labels() -> List[str]:
    """Return every year label that exists in the debt-years dimension table."""
    conn = _get_conn()
    try:
        cur = conn.execute("SELECT year_label FROM debt_years ORDER BY id;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_loan_facilities() -> List[str]:
    """Return the names of all loan facilities recorded in the database."""
    conn = _get_conn()
    try:
        cur = conn.execute("SELECT facility_name FROM loan_facilities ORDER BY id;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_total_capacity(facility_name: str) -> Optional[int]:
    """Return the total borrowing capacity (in thousands) for the specified facility."""
    conn = _get_conn()
    try:
        cur = conn.execute(
            "SELECT total_capacity FROM loan_facilities WHERE facility_name = ?;",
            (facility_name,),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_interest_rate(facility_name: str, as_of_date: str) -> Optional[float]:
    """Fetch the recorded interest rate (percentage) for a facility at a given date.

    Example
    -------
    >>> get_interest_rate("Revolving Credit Facility", "2018-12-31")
    3.92
    """
    conn = _get_conn()
    try:
        cur = conn.execute(
            """
            SELECT rate_percent
            FROM loan_interest_rates AS r
            JOIN loan_facilities       AS f ON f.id = r.facility_id
            WHERE f.facility_name = ? AND r.as_of_date = ?;
            """,
            (facility_name, as_of_date),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()