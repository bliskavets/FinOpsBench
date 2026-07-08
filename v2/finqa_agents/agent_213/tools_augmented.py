"""
tools_augmented.py
------------------
Extended toolbox that works with the *augmented* synthetic database
created by ``synthetic_db_generator_augmented.py``.  The schema is more
elaborate than in the minimal version, therefore the helper functions
are organised so that an agent has to combine multiple calls in order to
arrive at the final answer.

All functions are readonly wrappers around the SQLite database.  The DB
file is expected to live in the same directory as this module and be
named ``synthetic_finance.db``.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Union, Dict

_DB_FILENAME = "synthetic_finance.db"
_DB_PATH = Path(__file__).resolve().parent / _DB_FILENAME

# ---------------------------------------------------------------------------
# Internal helper – never exposed to the agent directly
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Union[Tuple, List] = ()):  # type: ignore
    """Execute a read-only query against the SQLite DB and return *all* rows."""
    conn = sqlite3.connect(_DB_PATH.as_posix())
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def list_statement_years() -> List[int]:
    """Return a sorted list of fiscal years for which we have a financial statement."""
    rows = _run_query("SELECT year FROM financial_statements ORDER BY year ASC;")
    return [r[0] for r in rows]


def get_statement_id_by_year(year: int) -> int:
    """Return the internal *statement_id* that belongs to the requested *year*.

    The statement-ID is required for deeper inspection of line items.
    """
    rows = _run_query("SELECT id FROM financial_statements WHERE year = ?;", (year,))
    if not rows:
        raise ValueError(f"No financial statement for fiscal year {year}.")
    return rows[0][0]


def list_line_item_names(statement_id: int) -> List[str]:
    """Return the names of *all* line-items that exist under *statement_id*."""
    rows = _run_query(
        "SELECT DISTINCT line_item FROM financial_line_items WHERE statement_id = ? ORDER BY line_item ASC;",
        (statement_id,),
    )
    return [r[0] for r in rows]


def get_line_item_amount(statement_id: int, line_item_name: str) -> float:
    """Return the *amount* (in millions) for a given *line_item_name*.

    Parameters
    ----------
    statement_id : int
        ID obtained from ``get_statement_id_by_year``.
    line_item_name : str
        The exact name of the requested line item (case-insensitive).
    """
    rows = _run_query(
        """
        SELECT amount FROM financial_line_items
        WHERE statement_id = ? AND LOWER(line_item) = LOWER(?);
        """,
        (statement_id, line_item_name),
    )
    if not rows:
        raise ValueError(
            f"Line-item '{line_item_name}' not found for statement-id {statement_id}."
        )
    return float(rows[0][0])


def compute_percentage_change(new_value: float, old_value: float, digits: int = 1) -> float:
    """Return the percentage change from *old_value* to *new_value*.

    A positive number indicates growth, a negative number indicates decline.
    The result is rounded to *digits* decimal places.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base value of zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, digits)

# ---------------------------------------------------------------------------
# Additional *decoy* helpers – they look useful but are not essential for
# solving the current task (they may serve as distraction for less robust
# agents).  They intentionally expose partial or unrelated data.
# ---------------------------------------------------------------------------

def get_total_operating_expenses(year: int) -> float:
    """Return the *operating_expenses* amount for the requested fiscal year.

    This function is **not** needed for the interest-income task, but is
    provided to emulate a realistic toolbox.
    """
    stmt_id = get_statement_id_by_year(year)
    return get_line_item_amount(stmt_id, "operating_expenses")


def list_all_available_metrics() -> List[str]:
    """Return a list of *all* unique line-item names across every year."""
    rows = _run_query("SELECT DISTINCT line_item FROM financial_line_items ORDER BY line_item ASC;")
    return [r[0] for r in rows]
