"""tools_augmented.py – Extended toolset for the *augmented* synthetic
finance environment.

The public API below is what an autonomous agent will receive.  Each function
is documented so the agent understands its purpose without seeing any SQL or
schema details.  No direct database access is exposed – all queries are
abstracted behind these helpers.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

###############################################################################
#                      Internal helpers (hidden from agent)                  #
###############################################################################

_DEFAULT_DB_PATH = "synthetic_finance.db"
_ENV_DB_PATH_KEY = "SYNTHETIC_FINANCE_DB_PATH"


def _db_path() -> str:
    """Return the path to the SQLite database, honouring the env-override if set."""
    return os.environ.get(_ENV_DB_PATH_KEY, _DEFAULT_DB_PATH)


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: tuple = ()) -> Optional[tuple]:
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

###############################################################################
#                            Public tools                                    #
###############################################################################

# ---------------------------------------------------------------------------
# Discovery helpers
# ---------------------------------------------------------------------------

def list_financial_categories() -> List[str]:
    """Return a sorted list with the *names* of all financial line-item categories
    available in the database (e.g., "debt securities and loans")."""
    rows = _fetch_all("SELECT name FROM category ORDER BY name ASC")
    return [r[0] for r in rows]


def list_years_for_category(category_name: str) -> List[int]:
    """Return the fiscal years for which the specified *category* has data.

    Args:
        category_name: Line-item name (case-insensitive).
    Returns:
        Sorted list of distinct years, e.g. [2013, 2014, 2015]."""
    rows = _fetch_all(
        """
        SELECT DISTINCT q.year
        FROM financials f
        JOIN category c ON c.id = f.category_id
        JOIN quarter  q ON q.id = f.quarter_id
        WHERE LOWER(c.name) = LOWER(?)
        ORDER BY q.year ASC
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def list_quarters_for_year(year: int) -> List[int]:
    """Return the list of *quarter numbers* (1-4) present for the given year."""
    rows = _fetch_all(
        "SELECT quarter FROM quarter WHERE year = ? ORDER BY quarter ASC", (year,)
    )
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Numeric retrieval helpers
# ---------------------------------------------------------------------------

def get_category_amount_for_quarter(
    category_name: str, year: int, quarter: int
) -> Optional[int]:
    """Get the *amount in millions* for the specified category, year and quarter.

    Example::
        get_category_amount_for_quarter("debt securities and loans", 2014, 2)

    Returns ``None`` if no record exists."""
    row = _fetch_one(
        """
        SELECT f.amount_millions
        FROM financials f
        JOIN category c ON c.id = f.category_id
        JOIN quarter  q ON q.id = f.quarter_id
        WHERE LOWER(c.name) = LOWER(?)  AND q.year = ? AND q.quarter = ?
        """,
        (category_name, year, quarter),
    )
    return row[0] if row else None

# Convenience wrappers for the specific line item of interest ----------------

def get_debt_sec_loans_amount_for_quarter(year: int, quarter: int) -> Optional[int]:
    """Shortcut specialised for the frequently requested category *debt securities
    and loans*."""
    return get_category_amount_for_quarter("debt securities and loans", year, quarter)

# ---------------------------------------------------------------------------
# Simple arithmetic helpers (delegate basic math to a tool so the agent can
# chain them instead of computing inside the LLM context)                    #
# ---------------------------------------------------------------------------

def sum_values(numbers: List[int]) -> int:
    """Return the arithmetic sum of all integers in *numbers*."""
    return sum(numbers)


def get_max_value(numbers: List[int]) -> Optional[int]:
    """Return the maximum value in the list or ``None`` if the list is empty."""
    return max(numbers) if numbers else None

# ---------------------------------------------------------------------------
# Decoy / Potentially misleading helpers (increase reasoning complexity) -----
# ---------------------------------------------------------------------------


def get_average_value(numbers: List[int]) -> Optional[float]:
    """Return the arithmetic mean of the provided list.  Not useful for the
    current task but available to the agent."""
    return (sum(numbers) / len(numbers)) if numbers else None


def get_equity_securities_total_for_year(year: int) -> Optional[int]:
    """Return the *yearly* total for the line-item "equity securities" by summing
    its four quarters.  Provided to introduce another possible reasoning path
    which does *not* lead to the correct answer for the task at hand."""
    quarters = list_quarters_for_year(year)
    per_q = [
        get_category_amount_for_quarter("equity securities", year, q) for q in quarters
    ]
    # Filter out None just in case
    per_q = [x for x in per_q if x is not None]
    return sum(per_q) if per_q else None
