import sqlite3
from typing import List, Dict, Optional

"""
A collection of higher-level helper functions ("tools") built on top of the
augmented SQLite database produced by `synthetic_db_generator_augmented.py`.

The goal is **not** to expose raw SQL to the agent but to offer semantically
meaningful building blocks that can be chained together to ultimately answer
questions about Entergy New Orleans’s gross operating revenues.

All functions below assume the database file lives in the current working
directory under the fixed name `synthetic_finance.db`.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helper
# ---------------------------------------------------------------------------

def _q(query: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only SQL query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public API ­– the actual tools
# ---------------------------------------------------------------------------

def list_factors_with_decrease(period: str) -> List[Dict]:
    """Return every revenue factor that has a *decrease* entry for a given period.

    The resulting list is **deduplicated at the factor level**.  Each element is
    a dictionary with the following keys:
        id              – Factor ID (int)
        factor_name     – Human-readable label (str)
        category_name   – Category the factor belongs to (str)

    Example
    -------
    >>> list_factors_with_decrease("2010-2011")
    [{'id': 1, 'factor_name': 'Electric fuel cost recovery revenues',
      'category_name': 'Fuel Costs'},
     ...]
    """
    rows = _q(
        """
        SELECT DISTINCT rf.id, rf.factor_name, c.name
        FROM   factor_amounts fa
               JOIN revenue_factors rf ON fa.factor_id = rf.id
               JOIN categories      c  ON rf.category_id = c.id
        WHERE  fa.period    = ?
          AND  fa.direction = 'decrease'
        """,
        (period,),
    )
    return [
        {
            "id": r[0],
            "factor_name": r[1],
            "category_name": r[2],
        }
        for r in rows
    ]


def get_factor_amount(
    factor_id: int,
    period: str,
    direction: str = "decrease",
) -> Optional[float]:
    """Fetch the numeric amount for the specified (factor, period, direction).

    Returns `None` when the amount was not disclosed or if no matching row
    exists.
    """
    rows = _q(
        """
        SELECT amount_million
        FROM   factor_amounts
        WHERE  factor_id = ? AND period = ? AND direction = ?
        """,
        (factor_id, period, direction),
    )

    if not rows:
        return None
    return rows[0][0]  # could be None when not disclosed


def get_factor_category(factor_id: int) -> Optional[str]:
    """Return the category name for a given factor ID (or None if not found)."""
    rows = _q(
        """
        SELECT c.name
        FROM   revenue_factors rf
               JOIN categories c ON rf.category_id = c.id
        WHERE  rf.id = ?
        """,
        (factor_id,),
    )
    return rows[0][0] if rows else None


def sum_numbers(values: List[Optional[float]]) -> float:
    """Sum a list of numbers while gracefully skipping `None`s."""
    return sum(v for v in values if v is not None)
