"""tools_augmented.py
A richer set of tools built on top of the augmented synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

Only *indirect* access to the SQLite database is exposed – agents must rely on
these abstractions to obtain financial facts.  Several helper / distraction
utilities are also provided so that the reasoning space is larger than the
minimal path required to solve the task.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple

DB_PATH = "synthetic_finance.db"

###############################################################################
# Low-level internal helpers (NOT exposed as tools – no docstring)
###############################################################################

def _query_db(query: str, params: Tuple | List = ()) -> List[Tuple]:
    """Run a read-only query against the SQLite DB and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tool functions start here
###############################################################################

def get_financial_statement_id(year: int, statement_type: str = "Balance Sheet") -> int:
    """Return the internal identifier (statement_id) of the requested financial
    statement.  If no statement exists for the given *year* and *statement_type*,
    -1 is returned.
    """
    rows = _query_db(
        """
        SELECT statement_id
        FROM financial_statements
        WHERE year = ? AND lower(statement_type) = lower(?);
        """,
        (year, statement_type),
    )
    return rows[0][0] if rows else -1


def get_balance_sheet_items(statement_id: int) -> Dict[str, int]:
    """Return all (item_name -> amount_millions) pairs that belong to the given
    *statement_id* in the *balance_sheet_items* table.  If the id is invalid an
    empty dict is returned.
    """
    rows = _query_db(
        """
        SELECT item_name, amount_millions
        FROM balance_sheet_items
        WHERE statement_id = ?;
        """,
        (statement_id,),
    )
    return {name: amt for name, amt in rows}


def list_item_names_for_year(year: int) -> List[str]:
    """Return the names of all balance-sheet items that exist for *year*.
    This can help an agent discover what granular data is available before
    fetching the actual amounts.
    """
    rows = _query_db(
        """
        SELECT DISTINCT b.item_name
        FROM balance_sheet_items AS b
        JOIN financial_statements AS s ON s.statement_id = b.statement_id
        WHERE s.year = ? AND s.statement_type = 'Balance Sheet';
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_item_amount_for_year(year: int, item_name: str) -> int | None:
    """Return the numeric amount (in millions) of *item_name* for the requested
    *year*.  If the item is absent, **None** is returned instead of raising.
    """
    rows = _query_db(
        """
        SELECT b.amount_millions
        FROM balance_sheet_items AS b
        JOIN financial_statements AS s ON s.statement_id = b.statement_id
        WHERE s.year = ?
          AND s.statement_type = 'Balance Sheet'
          AND lower(b.item_name) = lower(?);
        """,
        (year, item_name),
    )
    return rows[0][0] if rows else None


def get_glossary_definition(term: str) -> str | None:
    """Return the finance definition stored in the *glossary* table for *term*.
    If the term cannot be found, **None** is returned.
    """
    rows = _query_db("SELECT definition FROM glossary WHERE lower(term) = lower(?);", (term,))
    return rows[0][0] if rows else None


# --------------------------
# Distraction / bonus tools
# --------------------------

def get_financial_ratio(year: int, ratio_name: str) -> float | None:
    """Retrieve a pre-calculated financial ratio from the *ratios* table.  The
    agent **does not** need this for the working-capital task, but it can be
    useful in other analyses (included here to enlarge the tool set).
    """
    rows = _query_db(
        "SELECT value FROM ratios WHERE year = ? AND lower(ratio_name) = lower(?);",
        (year, ratio_name),
    )
    return rows[0][0] if rows else None


def sample_random_balance_sheet_items(year: int, n: int = 3) -> Dict[str, int]:
    """Return *n* random balance-sheet items for *year*.  Designed purely as a
    distraction / exploration helper; the chosen items may or may not be useful
    for the target calculation.
    """
    rows = _query_db(
        """
        SELECT b.item_name, b.amount_millions
        FROM balance_sheet_items AS b
        JOIN financial_statements AS s ON s.statement_id = b.statement_id
        WHERE s.year = ? AND s.statement_type = 'Balance Sheet'
        ORDER BY RANDOM()
        LIMIT ?;
        """,
        (year, n),
    )
    return {name: amt for name, amt in rows}

###############################################################################
# A small utility that can **compute** the current ratio from raw items.
# This is *purposefully* not required for deriving working capital but shows
# that arithmetic reasoning may happen inside the agent as well.
###############################################################################

def compute_current_ratio_from_items(year: int) -> float | None:
    """Derived helper that calculates Current Ratio = Current Assets / Current
    Liabilities directly from the database values (returns **None** if either
    component is missing).
    """
    ca = get_item_amount_for_year(year, "Current Assets")
    cl = get_item_amount_for_year(year, "Current Liabilities")
    if ca is None or cl in (None, 0):
        return None
    return ca / cl
