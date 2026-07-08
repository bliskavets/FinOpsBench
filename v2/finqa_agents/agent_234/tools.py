import sqlite3
from pathlib import Path
from typing import List, Union

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Tool definitions
###############################################################################

def list_all_assumption_changes() -> List[str]:
    """
    Return a list with the textual description of every assumption change that
    was evaluated for its impact on 2008 pension expense.

    Example output:
        [
            ".5% decrease in discount rate",
            ".5% decrease in expected long-term return on assets",
            ".5% increase in compensation rate"
        ]
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT assumption FROM pension_expense_impacts")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_pension_expense_impact(assumption_change: str) -> Union[float, None]:
    """
    Given the exact textual description of an assumption change (for instance
    ".5% decrease in discount rate"), return the estimated increase to 2008
    pension expense in millions of dollars. If the assumption is not found in
    the database, return None.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT impact_millions FROM pension_expense_impacts WHERE assumption = ?",
        (assumption_change,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row is not None else None
