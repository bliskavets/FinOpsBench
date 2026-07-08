"""
A richer toolset built on top of the *augmented* synthetic_finance.db database.
The goal is to expose granular data-access helpers so that an agent needs to
compose several of them (multi-hop reasoning) in order to answer questions like:
    "What percentage of total contractual cash obligations is operating leases?"

Notes
-----
* The database schema is created by `synthetic_db_generator_augmented.py`.
* Direct SQL access is NOT offered – every interaction must go through a tool.
"""

import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"  # default relative path used throughout the env

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Create a *read-only* connection to the local SQLite file."""
    # SQLite itself does not have a true read-only flag that works cross-platform,
    # so we simply open the DB normally.  The code in this environment never
    # performs write operations through the public tools.
    return sqlite3.connect(DB_PATH)

def _get_obligation_id(conn: sqlite3.Connection, obligation_name: str) -> Optional[int]:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id
          FROM obligations
         WHERE LOWER(name) = LOWER(?)
        """,
        (obligation_name,),
    )
    row = cur.fetchone()
    return None if row is None else row[0]


def _get_period_id(conn: sqlite3.Connection, period_code: str) -> Optional[int]:
    cur = conn.cursor()
    cur.execute("SELECT id FROM periods WHERE code = ?;", (period_code,))
    row = cur.fetchone()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_all_obligations() -> List[str]:
    """Return **all** obligation names stored in the database (alphabetical).

    This includes both core obligations and distractor obligations.
    An agent may need to inspect this list before deciding which items are
    relevant for a particular task.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM obligations ORDER BY LOWER(name);")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_available_period_codes() -> List[str]:
    """Return a list of all period codes present in the `periods` table.

    Example output: ["LT1Y", "1_3Y", "4_5Y", "GT5Y", "TOTAL"]
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT code FROM periods ORDER BY id;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_obligation_period_amount(obligation_name: str, period_code: str) -> Optional[float]:
    """Return the *specific* amount (in millions) for a given obligation & period.

    If no amount is stored (NULL) the function returns ``None``.
    """
    conn = _get_connection()
    try:
        oid = _get_obligation_id(conn, obligation_name)
        if oid is None:
            raise ValueError(f"Obligation '{obligation_name}' not found.")

        pid = _get_period_id(conn, period_code)
        if pid is None:
            raise ValueError(f"Period code '{period_code}' not found.")

        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_mln
              FROM payments
             WHERE obligation_id = ? AND period_id = ?
            """,
            (oid, pid),
        )
        row = cur.fetchone()
        return None if row is None else (None if row[0] is None else float(row[0]))
    finally:
        conn.close()


def get_total_amount_for_obligation(obligation_name: str) -> float:
    """Convenience wrapper that fetches the *TOTAL* period amount for an obligation.

    Equivalent to: ``get_obligation_period_amount(name, "TOTAL")`` but raises a
    helpful error if the data is missing.
    """
    amount = get_obligation_period_amount(obligation_name, "TOTAL")
    if amount is None:
        raise ValueError(
            f"No total amount recorded for obligation '{obligation_name}'.")
    return amount


def calculate_percentage(part: float, whole: float, decimals: int = 2) -> float:
    """Compute ``part`` as a percentage of ``whole`` and round to *decimals* places."""
    if whole == 0:
        raise ZeroDivisionError("Argument 'whole' must be non-zero.")
    pct = (part / whole) * 100.0
    return round(pct, decimals)


# ---------------------------------------------------------------------------
# *Distractor* tools – these are not required for the correct answer but add
#                    extra surface area that could mislead naive agents.
# ---------------------------------------------------------------------------

def find_obligations_by_keyword(keyword: str) -> List[str]:
    """Return obligation names that CONTAIN the provided keyword (case-insensitive)."""
    pattern = f"%{keyword.lower()}%"
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT name FROM obligations
             WHERE LOWER(name) LIKE ?
             ORDER BY LOWER(name)
            """,
            (pattern,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_random_distractor_amount() -> float:
    """Return a *random* amount from a distractor obligation (any period).

    Solely exists to serve as a potential red-herring for exploratory agents.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.amount_mln
              FROM payments p
         LEFT JOIN obligations o ON o.id = p.obligation_id
             WHERE o.category = 'distractor' AND p.amount_mln IS NOT NULL
             ORDER BY RANDOM() LIMIT 1;
            """
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("No distractor amounts found. Database seed error.")
        return float(row[0])
    finally:
        conn.close()
