import sqlite3
from typing import List, Union

"""
High-level helper tools for the contractual-obligations synthetic database.
Each tool opens the local SQLite database (``synthetic_finance.db`` in the
working directory) *read-only*, executes a narrowly-scoped query and returns a
Python value.  The agent is therefore forced to combine several tools to reach
the final answer.

NOTE:  The functions purposefully expose *only* the tiny slice of data that is
needed to solve the task.  There is no generic "run_sql" escape hatch.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers                                                           #
# ---------------------------------------------------------------------------

def _fetch_single(query: str, params: Union[tuple, list] = ()) -> float:
    """Utility that executes *query* expecting a single numeric result."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no result; parameters were: " + str(params))
    return row[0]

# ---------------------------------------------------------------------------
# Public tools                                                               #
# ---------------------------------------------------------------------------

def list_obligation_categories() -> List[str]:
    """Return the list of obligation category names present in the table."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT category FROM obligations ORDER BY id")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_total_for_category(category: str) -> float:
    """Return the *total* amount (in millions) for the given obligation category."""
    return _fetch_single(
        "SELECT total FROM obligations WHERE category = ?", (category,)
    )


def get_fiscal_2019_for_category(category: str) -> float:
    """Return the amount (in millions) due in fiscal 2019 for the given category."""
    return _fetch_single(
        "SELECT fiscal_2019 FROM obligations WHERE category = ?", (category,)
    )


def get_overall_total_obligations() -> float:
    """Return the grand-total across *all* categories (mainly a distractor)."""
    return _fetch_single("SELECT SUM(total) FROM obligations")


__all__ = [
    "list_obligation_categories",
    "get_total_for_category",
    "get_fiscal_2019_for_category",
    "get_overall_total_obligations",
]
