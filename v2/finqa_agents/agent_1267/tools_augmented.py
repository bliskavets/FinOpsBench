"""tools_augmented.py
--------------------------------
A richer collection of SAFE, high-level helper functions that sit on top of
`synthetic_finance.db` produced by **synthetic_db_generator_augmented.py**.
The goal is to give tool-using agents enough power to navigate the augmented
schema while preventing raw SQL access.

All monetary figures are expressed in *millions of US dollars* exactly as
stored in the underlying database.
"""

import os
import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    db_path = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")
    uri = f"file:{db_path}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

# 1) Discovery helpers -------------------------------------------------------

def list_categories() -> List[str]:
    """Return all high-level obligation categories available in the DB."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name ASC")
    return [r[0] for r in rows]


def list_obligation_types_by_category(category_name: str) -> List[str]:
    """Return obligation type names that belong to the specified *category*."""
    rows = _fetchall(
        """
        SELECT ot.name
        FROM obligation_types ot
        JOIN categories c ON c.category_id = ot.category_id
        WHERE c.name = ?
        ORDER BY ot.name ASC
        """,
        (category_name,),
    )
    return [r[0] for r in rows]

# 2) Amount retrieval --------------------------------------------------------

def get_obligation_amount(type_name: str, fiscal_year: int, bucket: str = "total") -> float:
    """Return the *amount* (in millions of USD) for a given obligation *type*,
    *fiscal_year* and *bucket* (e.g. ``"total"``, ``"less_than_1_year"`` …).
    Raises ValueError if the combination is not found.
    """
    row = _fetchone(
        """
        SELECT oa.amount
        FROM obligation_amounts oa
        JOIN obligation_types ot ON ot.type_id = oa.type_id
        WHERE ot.name = ? AND oa.fiscal_year = ? AND oa.bucket = ?
        """,
        (type_name, fiscal_year, bucket),
    )
    if row is None:
        raise ValueError(
            f"No amount found for type='{type_name}', year={fiscal_year}, bucket='{bucket}'."
        )
    return float(row[0])

# 3) Convenience maths -------------------------------------------------------

def calculate_percentage(numerator: float, denominator: float, rounded: bool = True) -> str:
    """Return *numerator / denominator* expressed as a percent string.

    If *rounded* is True (default) the value is rounded to the nearest whole
    number, emulating typical financial-statement presentation.
    """
    if denominator == 0:
        raise ZeroDivisionError("Cannot calculate percentage with a zero denominator.")
    pct = (numerator / denominator) * 100
    if rounded:
        pct = round(pct)
    return f"{pct}%"


# 4) Distractor / non-essential tools ---------------------------------------


def sample_random_obligation_type() -> str:
    """Return the name of a *random* obligation type (may or may not be useful)."""
    rows = _fetchall("SELECT name FROM obligation_types ORDER BY RANDOM() LIMIT 1")
    return rows[0][0] if rows else ""


# Registry for reflection ----------------------------------------------------
__all__ = [
    "list_categories",
    "list_obligation_types_by_category",
    "get_obligation_amount",
    "calculate_percentage",
    "sample_random_obligation_type",
]
