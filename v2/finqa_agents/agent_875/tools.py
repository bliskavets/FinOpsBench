import sqlite3
import os
from typing import Dict, List, Union

"""
Tools layer (step 3)
--------------------
These are *very small* abstractions that sit on top of the SQLite database built
by `synthetic_db_generator.py`.  The agent will only see these call-level
interfaces – it never touches SQL directly.

The design purposefully requires the agent to make several calls (multi-hop
reasoning) before it can arrive at the final numeric answer.  For instance, an
agent will typically:
    1. call `retrieve_equity_plan_details('total')` to fetch the outstanding
       share count and weighted-average exercise price that apply to the entire
       equity compensation plan universe; then
    2. call `multiply_share_price(shares, price)` to compute the gross cash
       proceeds; finally
    3. (optionally) call `round_to_nearest_dollar(value)` so the output matches
       normal SEC disclosure convention (whole-dollar rounding).

Nothing in these helpers leaks the final answer – the agent must still piece the
information together.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH: str = os.environ.get("FINANCE_DB", "synthetic_finance.db")


def _query_single_value(category: str, column: str) -> Union[int, float]:
    """Low-level helper (not exported) that pulls a single column from the DB."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT {column}
        FROM   equity_compensation_plans
        WHERE  category = ?
        """,
        (category,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown category '{category}' or column '{column}'.")
    return row[0]


# ---------------------------------------------------------------------------
# Public tools that the agent may import & call
# ---------------------------------------------------------------------------

def list_equity_plan_categories() -> List[str]:
    """Return all plan categories stored in the database (including the total)."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT category FROM equity_compensation_plans ORDER BY id;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def retrieve_equity_plan_details(category: str) -> Dict[str, Union[int, float]]:
    """Return the disclosure metrics for a single equity-compensation bucket.

    Keys in the returned dict:
        outstanding_shares   – column (a)
        weighted_avg_price   – column (b)
        remaining_available  – column (c)
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT outstanding_shares, weighted_avg_price, remaining_available
        FROM   equity_compensation_plans
        WHERE  category = ?;
        """,
        (category,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown category '{category}'.")
    return {
        "outstanding_shares": row[0],
        "weighted_avg_price": row[1],
        "remaining_available": row[2],
    }


def multiply_share_price(number_of_shares: int, exercise_price: float) -> float:
    """Simple arithmetic helper: shares × exercise price → dollars."""
    return number_of_shares * exercise_price


def round_to_nearest_dollar(amount: float) -> int:
    """Round the dollar amount to the nearest whole dollar."""
    return round(amount)
