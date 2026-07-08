import sqlite3
from typing import List, Tuple, Optional

"""
Augmented toolkit for interacting with the synthetic_finance.db database that
models a (partial) cash-flow statement.  None of the helpers expose raw SQL –
all access is wrapped in semantic, human-readable functions that an agent can
invoke.  Some of the tools are essential to reach the correct answer, whereas
others are purely distractors.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Core helpers ‑- required for the shortest path to the answer
# ---------------------------------------------------------------------------

def get_cash_flow_statement_id(year: int, db_path: Optional[str] = None) -> int:
    """Return the primary-key *id* of the cash-flow statement for *year*.

    A cash-flow statement groups together many financing line-items.  Agents
    need this *statement_id* to query individual amounts using other tools.
    """
    if db_path is None:
        db_path = DB_PATH

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id FROM cash_flow_statements WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No cash-flow statement found for fiscal year {year}.")
    return row[0]


def list_financing_line_items(statement_id: int, db_path: Optional[str] = None) -> List[Tuple[str, float]]:
    """Return *all* financing line-items (name, amount) for a given statement.

    This is a broad tool that returns noisy data – useful but forces the agent
    to pick the correct line-item from the list.
    """
    if db_path is None:
        db_path = DB_PATH

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT line_item_name, amount
        FROM financing_line_items
        WHERE statement_id = ?;
        """,
        (statement_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [(name, amt) for name, amt in rows]


def get_financing_line_item_amount(statement_id: int, line_item_name: str, db_path: Optional[str] = None) -> float:
    """Return the *amount* (in millions USD) for a specific financing line item.

    Parameters
    ----------
    statement_id : int
        The identifier obtained from `get_cash_flow_statement_id`.
    line_item_name : str
        Exact name of the line item (e.g. "net_cash_used_in_financing_activities").
    """
    if db_path is None:
        db_path = DB_PATH

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM financing_line_items
        WHERE statement_id = ? AND line_item_name = ?;
        """,
        (statement_id, line_item_name),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"Line item '{line_item_name}' not found for statement_id {statement_id}."
        )
    return row[0]


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Return percentage change from *old_value* to *new_value*.

    Formula: (new − old) / old * 100.  Sign is preserved.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot calculate percentage change from zero base value.")
    return (new_value - old_value) / old_value * 100

# ---------------------------------------------------------------------------
# Supplementary / distractor helpers – NOT needed for the optimal path
# ---------------------------------------------------------------------------

def list_years_with_statements(db_path: Optional[str] = None) -> List[int]:
    """Return all fiscal years for which a cash-flow statement exists."""
    if db_path is None:
        db_path = DB_PATH
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT year FROM cash_flow_statements ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_random_financial_ratio(year: int) -> float:  # pure distraction
    """Return a fake financial ratio for *year*.

    This tool serves as irrelevant noise and has no connection with the
    question at hand.
    """
    import random

    random.seed(year)  # deterministic per year for reproducibility
    return round(random.uniform(0.05, 0.45), 3)


def calculate_absolute_value(number: float) -> float:  # minor distraction
    """Return the absolute value of *number*."""
    return abs(number)
