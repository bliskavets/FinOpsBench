import sqlite3
from typing import List, Dict

# Default path for the synthetic database that the generator creates
DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Tool 1
# -----------------------------------------------------------------------------

def list_capital_adjustments() -> List[Dict]:
    """Return basic information about every capital adjustment in the database.

    Output format:
        A list of dictionaries, each of which has the following keys:
            - id (int): primary-key identifier of the adjustment
            - description (str): text description of the adjustment

    The agent can call this tool first to discover which adjustments exist
    and obtain the corresponding *id* values that will be required for the
    more specific lookup tool.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, description FROM capital_adjustments")
    rows = cur.fetchall()
    conn.close()

    return [{"id": row[0], "description": row[1]} for row in rows]


# -----------------------------------------------------------------------------
# Tool 2
# -----------------------------------------------------------------------------

def get_adjustment_amount(adjustment_id: int) -> int:
    """Retrieve the *amount_millions* field for a specific capital adjustment.

    Args:
        adjustment_id (int): The primary-key identifier obtained via
            `list_capital_adjustments()`.

    Returns:
        int: The adjustment amount in millions of dollars.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_millions FROM capital_adjustments WHERE id = ?", (adjustment_id,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No adjustment found with id={adjustment_id}")

    return row[0]


# -----------------------------------------------------------------------------
# Tool 3 (utility)
# -----------------------------------------------------------------------------

def sum_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of a list of integers.

    Although trivial, exposing this as a tool forces the agent to make an
    additional call, lengthening the reasoning chain in a controlled way.
    """
    return sum(numbers)


__all__ = [
    "list_capital_adjustments",
    "get_adjustment_amount",
    "sum_numbers",
]