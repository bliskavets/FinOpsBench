import os
import sqlite3
from typing import List, Tuple, Optional

"""Augmented tool-set for the synthetic financial environment.

The database is produced by ``synthetic_db_generator_augmented.py`` and has a
slightly more sophisticated schema than the original simple version.  The tools
exposed here *hide* raw SQL details from an agent and present semantically
meaningful endpoints.  Several extra helper tools that are *not* required for
answering the target question are also exposed so that an agent must decide
which ones to employ.
"""

# ---------------------------------------------------------------------------
# Configuration helpers
# ---------------------------------------------------------------------------
DB_PATH: str = os.getenv("SYN_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic database."""
    # SQLite does not have a true read-only DSN, but using uri=True with
    # immutable=1 is close enough for our purposes.  We fall back to a normal
    # connection if immutable mount fails (e.g., on some systems).
    uri = f"file:{DB_PATH}?mode=ro&immutable=1"
    try:
        return sqlite3.connect(uri, uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Core tools required for the *correct* reasoning chain
# ---------------------------------------------------------------------------

def list_statement_types(year: int) -> List[str]:
    """Return all statement types that exist for a particular year.

    Example
    -------
    >>> list_statement_types(2016)
    ['GAAP', 'NonGAAP']
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT statement_type
        FROM statements
        WHERE year = ?
        ORDER BY statement_type COLLATE NOCASE
        """,
        (year,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_statement_id(year: int, statement_type: str) -> Optional[int]:
    """Return the *statement_id* for a given (year, statement_type) pair.

    If no such row exists, ``None`` is returned.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id
        FROM statements
        WHERE year = ? AND LOWER(statement_type) = LOWER(?)
        LIMIT 1
        """,
        (year, statement_type),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


def list_item_codes(statement_id: int) -> List[str]:
    """List all *item_code*s that belong to a particular financial statement."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT item_code
        FROM statement_items
        WHERE statement_id = ?
        ORDER BY item_code
        """,
        (statement_id,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_item_value(statement_id: int, item_code: str) -> float:
    """Return the numeric *value* (in millions) of a specific line-item.

    An error is raised if the (statement_id, item_code) pair cannot be found.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM statement_items
        WHERE statement_id = ? AND item_code = ?
        LIMIT 1
        """,
        (statement_id, item_code),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"Item code '{item_code}' not found for statement_id={statement_id}."
        )
    return float(row[0])


def compute_net_income(operating_income: float, income_tax_expense: float) -> int:
    """Simple arithmetic helper: Operating Income – Income Tax Expense (rounded)."""
    return int(operating_income - income_tax_expense)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not needed for the optimal solution)
# ---------------------------------------------------------------------------

def get_net_income_direct(statement_id: int) -> Optional[float]:
    """Return *Net Income* directly if the statement already provides it.

    Some statements (e.g., Non-GAAP) include NET_INC; GAAP 2016 does **not**.
    If the item is missing, ``None`` is returned.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM statement_items
        WHERE statement_id = ? AND item_code = 'NET_INC'
        LIMIT 1
        """,
        (statement_id,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


def get_segment_operating_income(year: int, segment_name: str) -> Optional[float]:
    """Return operating income for a particular business *segment* (if any)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT operating_income
        FROM segment_operating_income
        WHERE year = ? AND LOWER(segment_name) = LOWER(?)
        LIMIT 1
        """,
        (year, segment_name),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


__all__ = [
    # Core chain tools
    "list_statement_types",
    "get_statement_id",
    "list_item_codes",
    "get_item_value",
    "compute_net_income",
    # Additional / distractor tools
    "get_net_income_direct",
    "get_segment_operating_income",
]