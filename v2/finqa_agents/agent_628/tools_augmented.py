import sqlite3
from typing import List, Optional

"""
tools_augmented.py
------------------
A richer abstraction layer on top of the **augmented** synthetic_finance.db
schema.  The schema (see `synthetic_db_generator_augmented.py`) now contains
three tables.

    - financial_statements       (one header row per statement/year)
    - statement_line_items       (all numeric line-items for a statement)
    - line_item_aliases          (mapping of canonical <-> alias names)

The tools below purposely expose *incremental* functionality so that an
agent has to make at least TWO hops to discover the final answer.

IMPORTANT:  All SQL is kept *inside* the tool implementation.  Agents can
only use the functions defined here—*never* raw SQL.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper / Internal utilities (not meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _execute_scalar(query: str, params: tuple) -> Optional[any]:
    """Run a query expected to return exactly **one** column from the first
    row or `None` if no rows match.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_financial_statement_id(year: int, statement_type: str = "Cash-Flow Statement") -> int:
    """Return the unique identifier for a given yearly statement.

    Example use-case:
        >>> sid = get_financial_statement_id(2007)
    """
    sid = _execute_scalar(
        """
        SELECT id
        FROM financial_statements
        WHERE year = ? AND statement_type = ?
        LIMIT 1;
        """,
        (year, statement_type),
    )
    if sid is None:
        raise ValueError(f"No {statement_type} found for year {year}.")
    return int(sid)


def list_line_items(statement_id: int) -> List[str]:
    """List *all* line-item names available for a specific statement.

    This intentionally reveals *both* relevant and distracting rows.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT line_item_name
            FROM statement_line_items
            WHERE statement_id = ?
            ORDER BY line_item_name COLLATE NOCASE;
            """,
            (statement_id,),
        )
        items = [row[0] for row in cur.fetchall()]
    return items


def map_to_canonical_line_item(alias: str) -> str:
    """Return the *canonical* name for a line-item alias.

    If the alias is already canonical or if no mapping exists, the same
    string is returned.  The function lookup is **case-insensitive**.
    """
    canonical = _execute_scalar(
        """
        SELECT canonical_name
        FROM line_item_aliases
        WHERE LOWER(alias) = LOWER(?)
        LIMIT 1;
        """,
        (alias,),
    )
    return canonical if canonical else alias


def get_line_item_amount(statement_id: int, line_item_name: str) -> float:
    """Retrieve the numeric amount (in millions USD) for a single line item.

    The lookup is case-insensitive and matches the *canonical* name.
    """
    # First normalise the requested label to its canonical form
    canonical_name = map_to_canonical_line_item(line_item_name)

    amount = _execute_scalar(
        """
        SELECT amount_millions
        FROM statement_line_items
        WHERE statement_id = ? AND LOWER(line_item_name) = LOWER(?)
        LIMIT 1;
        """,
        (statement_id, canonical_name),
    )
    if amount is None:
        raise ValueError(
            f"Line-item '{line_item_name}' (canonical='{canonical_name}') not found in statement {statement_id}."
        )
    return float(amount)


def list_available_years(statement_type: str = "Cash-Flow Statement") -> List[int]:
    """Return a sorted list of years that have at least one statement of the
    requested type.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT year
            FROM financial_statements
            WHERE statement_type = ?
            ORDER BY year;
            """,
            (statement_type,),
        )
        years = [row[0] for row in cur.fetchall()]
    return years


# ---------------------------------------------------------------------------
# Generic math / formatting utilities (similar to the basic tools)
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float, decimal_places: int = 1) -> str:
    """Compute percentage change from old_value → new_value and format it with
    a trailing '%'.
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{round(pct, decimal_places)}%"


# ---------------------------------------------------------------------------
# Potential *trap* / distraction helpers (EXPOSED but unused by the ground-truth plan)
# ---------------------------------------------------------------------------

def get_free_cash_flow(year: int) -> float:
    """Return the *free cash flow* figure for the specified year.

    This line-item is present in the DB but **not** required for the task.
    """
    sid = get_financial_statement_id(year)
    return get_line_item_amount(sid, "free cash flow")
