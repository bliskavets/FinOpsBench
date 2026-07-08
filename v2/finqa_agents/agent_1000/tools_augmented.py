import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Location of the augmented synthetic database.  The generator script
# (synthetic_db_generator_augmented.py) must have been executed beforehand so
# that this file exists and contains the expected schema.
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools).
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {DB_PATH}. Run the "
            "synthetic_db_generator_augmented.py script first."
        )

    # `check_same_thread=False` so that multiple calls from the same process
    # (e.g. when an agent uses concurrent tool invocations) do not raise.
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def _fetchone(cursor) -> Optional[sqlite3.Row]:
    row = cursor.fetchone()
    return row if row and row[0] is not None else None


# ---------------------------------------------------------------------------
# Primary tools that an agent *should* leverage.
# ---------------------------------------------------------------------------

def list_available_fiscal_years() -> List[int]:
    """Return all fiscal years available in the database, in ascending order."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT year FROM fiscal_years ORDER BY year ASC")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_year_ids_in_range(start_year: int, end_year: int) -> List[int]:
    """Return *row-ids* from the `fiscal_years` table for years within range.

    Parameters
    ----------
    start_year : int
    end_year   : int

    Returns
    -------
    List[int]
        Primary-keys (IDs) corresponding to the requested fiscal years.  If a
        specific year is missing from the DB it will simply be absent from the
        returned list.  The order matches the chronological year order.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT id
            FROM   fiscal_years
            WHERE  year BETWEEN ? AND ?
            ORDER  BY year ASC
            """,
            (start_year, end_year),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_category_id_by_name(category_name: str) -> int:
    """Return the primary-key of a deduction category given its name."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT id FROM deduction_categories WHERE name = ?", (category_name,)
        )
        row = _fetchone(cur)
        if row is None:
            raise ValueError(f"Category '{category_name}' not found in the database.")
        return int(row[0])
    finally:
        conn.close()


def get_deduction_amount(year_id: int, category_id: int) -> Optional[float]:
    """Return the deduction *amount* for a given (year, category).

    If no matching entry exists, `None` is returned instead of raising.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT amount
            FROM   deduction_entries
            WHERE  fiscal_year_id = ? AND category_id = ?
            """,
            (year_id, category_id),
        )
        row = _fetchone(cur)
        return float(row[0]) if row else None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (can mislead an uncareful agent).
# ---------------------------------------------------------------------------

def get_addition_amount_for_year(year: int) -> Optional[float]:
    """Return the *addition* (not deduction!) amount for a given fiscal year."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT a.amount
            FROM   additions_entries AS a
            JOIN   fiscal_years       AS f ON f.id = a.fiscal_year_id
            WHERE  f.year = ?
            """,
            (year,),
        )
        row = _fetchone(cur)
        return float(row[0]) if row else None
    finally:
        conn.close()


def get_total_deduction_amount_for_category(category_name: str) -> float:
    """Return the *total* deductions across *all* years for the given category."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT SUM(de.amount)
            FROM   deduction_entries AS de
            JOIN   deduction_categories AS dc ON dc.id = de.category_id
            WHERE  dc.name = ?
            """,
            (category_name,),
        )
        row = _fetchone(cur)
        return float(row[0]) if row else 0.0
    finally:
        conn.close()
