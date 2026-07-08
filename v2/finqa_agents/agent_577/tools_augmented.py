import sqlite3
from typing import List

"""
A richer, lower-level toolset that works on top of the *augmented* synthetic
finance database produced by ``synthetic_db_generator_augmented.py``.
The functions deliberately expose information in small, orthogonal chunks so
that an agent has to chain multiple calls (multiple hops) to solve the task.
A handful of irrelevant / misleading helpers are also included to raise the
reasoning bar.
"""

DB_PATH = "synthetic_finance.db"  # all tools look for the DB at this path

# ---------------------------------------------------------------------------
# Internal helpers – *not* exposed as tools
# ---------------------------------------------------------------------------

def _query(sql: str, params: tuple = (), fetch_one: bool = False):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    if fetch_one:
        row = cur.fetchone()
        conn.close()
        if row is None:
            raise ValueError("Query returned no result – check parameters.")
        return row
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Exposed tools – THESE ARE WHAT THE AGENT CAN CALL
# ---------------------------------------------------------------------------

def list_single_year_labels_between(start_year: int, end_year: int) -> List[str]:
    """Return *labels* (e.g. "2009") for fiscal years that are *exactly* four
    digits and within the inclusive range provided. Sorted ascending."""
    rows = _query(
        """
        SELECT label FROM fiscal_years
        WHERE year_int BETWEEN ? AND ?
          AND LENGTH(label) = 4    -- exclude labels like "2013 and thereafter"
        ORDER BY year_int
        """,
        (start_year, end_year),
    )
    return [r[0] for r in rows]


def map_year_label_to_id(label: str) -> int:
    """Translate a fiscal year *label* (e.g. "2010") into its internal id."""
    (fid,) = _query(
        "SELECT id FROM fiscal_years WHERE label = ?", (label,), fetch_one=True
    )
    return fid


def get_category_id(category_name: str) -> int:
    """Return the internal id of a lease category given its human name."""
    (cid,) = _query(
        "SELECT id FROM lease_categories WHERE name = ?", (category_name,),
        fetch_one=True,
    )
    return cid


def get_lease_obligation_amount(fiscal_year_id: int, category_id: int, obligation_type: str) -> float:
    """Fetch the *amount* (float) for the specified combination.

    Parameters
    ----------
    fiscal_year_id : int
        id obtained from map_year_label_to_id().
    category_id : int
        id obtained from get_category_id().
    obligation_type : str
        One of the obligation types stored in the DB (e.g. "rent",
        "sublease_income", etc.).
    """
    (amt,) = _query(
        """
        SELECT amount FROM lease_obligations
        WHERE fiscal_year_id = ? AND category_id = ? AND obligation_type = ?
        """,
        (fiscal_year_id, category_id, obligation_type),
        fetch_one=True,
    )
    return float(amt)


# ---------------------------------------------------------------------------
# Utility tools that may or may not be useful (some are pure distractors)
# ---------------------------------------------------------------------------

def compute_range(values: List[float]) -> float:
    """Return max(values) – min(values). Raises if list is empty."""
    if not values:
        raise ValueError("Cannot compute range of empty list")
    return max(values) - min(values)


def list_all_categories() -> List[str]:
    """Return the full list of available lease category *names*."""
    rows = _query("SELECT name FROM lease_categories")
    return [r[0] for r in rows]


def get_sublease_income_amount(fiscal_year_id: int, category_id: int) -> float:
    """Distractor: fetch *sublease_income* (might be negative) for a combo."""
    (amt,) = _query(
        """
        SELECT amount FROM lease_obligations
        WHERE fiscal_year_id = ? AND category_id = ? AND obligation_type = 'sublease_income'
        """,
        (fiscal_year_id, category_id),
        fetch_one=True,
    )
    return float(amt)


def random_guarantee_amount(year_label: str, subsidiary: str) -> float:
    """Totally irrelevant helper – returns a guarantee amount for fun."""
    fy_id = map_year_label_to_id(year_label)
    (amt,) = _query(
        """
        SELECT guarantee_amount FROM guarantees
        WHERE fiscal_year_id = ? AND subsidiary = ?
        """,
        (fy_id, subsidiary),
        fetch_one=True,
    )
    return float(amt)  # this has nothing to do with the question
