import os
import sqlite3
from typing import List, Optional

"""
A lightweight toolset that allows a language-model agent to explore the synthetic
finance database without giving it raw SQL powers.  Each tool wraps a very small
piece of information so that the agent must compose multiple calls in order to
arrive at the final answer.

Only the functions defined below are exposed to the agent.  Direct SQL access
is intentionally **not** provided.
"""

# Location of the SQLite DB.  The test harness can override this by defining the
# environment variable `SYNTHETIC_DB_PATH`.  Otherwise we fall back to the
# default file name used by the DB generator script.
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetch_one(query: str, params: tuple) -> Optional[int]:
    """Helper internal function – executes a scalar SELECT and returns the value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_financing_categories(year: int) -> List[str]:
    """Return a list of all financing obligation category names that exist for a
    particular fiscal year.  The order mirrors the insertion order.

    Example:
        >>> list_financing_categories(2006)
        [
            'american tower credit facility',
            'spectrasite credit facility',
            ...
            'total',
            'current_portion'
        ]
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT category
              FROM financing_outstanding
             WHERE year = ?
             ORDER BY rowid;   -- preserves insertion order for readability
            """,
            (year,),
        )
        return [r[0] for r in cur.fetchall()]


def get_outstanding_amount(year: int, category: str) -> Optional[int]:
    """Return the amount outstanding (in thousands) for a single category / year.
    If the (year, category) pair does not exist, the function returns None so
    the agent can detect invalid look-ups and recover.
    """
    return _fetch_one(
        """
        SELECT amount_thousands
          FROM financing_outstanding
         WHERE year = ? AND category = ?;
        """,
        (year, category),
    )


def compute_percentage(numerator: int, denominator: int, precision: int = 2) -> float:
    """Utility helper that returns a percentage (0-100) given a numerator and a
    denominator.  By default the value is rounded to two decimal places so that
    the agent can decide later how to format the final answer (e.g., whole
    number vs. one decimal place).
    """
    if denominator == 0:
        raise ValueError("Denominator must be non-zero to compute a percentage.")
    pct = numerator / denominator * 100
    return round(pct, precision)


# A tiny convenience to let an agent discover which fiscal years are available.
# This is *not* necessary for solving the current task but provides a potential
# distractor path in the environment.

def list_available_years() -> List[int]:
    """Return all distinct fiscal years present in the synthetic database."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM financing_outstanding ORDER BY year;")
        return [r[0] for r in cur.fetchall()]