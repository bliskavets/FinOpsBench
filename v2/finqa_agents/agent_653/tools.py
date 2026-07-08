import sqlite3
from typing import List

"""Tools for interacting with the synthetic finance database.
Each tool is a plain Python function that performs a single, well-described
piece of work.  They are designed to be composed by an autonomous agent.

IMPORTANT:  None of the tools expose raw SQL access.  Instead they provide a
clean, task-oriented API over the underlying data so that an agent must chain
multiple tools together to arrive at the final answer.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – internal use only (not a tool).
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only SELECT against the SQLite DB and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_all_share_classes() -> List[str]:
    """Return a list of all share class names that have dividend information.

    Example return value: ["Class C Series II", "Class C Series III"]
    """
    rows = _fetchall("SELECT DISTINCT class_series FROM dividend_payments ORDER BY class_series;")
    return [r[0] for r in rows]


def get_dividend_amount_billions(class_series: str) -> float:
    """Return the dividend amount (in billions of USD) for a given share class.

    Parameters
    ----------
    class_series : str
        The exact name of the share class — e.g. "Class C Series II".
    """
    rows = _fetchall(
        "SELECT amount_billions FROM dividend_payments WHERE class_series = ?;",
        (class_series,),
    )
    if not rows:
        raise ValueError(f"No dividend data found for share class: {class_series}")
    # There should be exactly one row per class in this simple schema.
    return float(rows[0][0])


def add_numbers(a: float, b: float) -> float:
    """Add two numeric values and return the sum.

    Although trivial, providing arithmetic as a tool forces the agent to make
    an explicit multi-hop plan instead of relying on in-head calculation alone.
    """
    return a + b
