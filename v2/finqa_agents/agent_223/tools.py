import sqlite3
from typing import List, Dict, Optional

DB_PATH = "synthetic_finance.db"  # All tools will look for the database under this name in CWD


def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to run a read-only query against the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def list_gross_operating_revenue_factors(direction: Optional[str] = None) -> List[Dict]:
    """
   Retrieve all factors (and their numeric amounts, when available) that affected
    Entergy New Orleans's gross operating revenues.

    Parameters
    ----------
    direction : str | None
        If provided ("increase" or "decrease"), only factors with the matching
        direction will be returned.  If None, all factors are returned.

    Returns
    -------
    List[dict]
        Each element is a dictionary with the following keys:
            - id (int)
            - factor_name (str)
            - direction (str)
            - amount_million (float | None)
    """
    if direction is None:
        rows = _run_query("SELECT id, factor_name, direction, amount_million FROM gross_operating_revenue_factors")
    else:
        rows = _run_query(
            "SELECT id, factor_name, direction, amount_million FROM gross_operating_revenue_factors WHERE direction = ?",
            (direction,),
        )

    return [
        {
            "id": row[0],
            "factor_name": row[1],
            "direction": row[2],
            "amount_million": row[3],
        }
        for row in rows
    ]


def get_factor_amount_by_id(factor_id: int) -> Optional[float]:
    """
    Fetch the numeric amount (in millions) for a particular factor id.  Returns
    None when the amount is not available in the database.
    """
    rows = _run_query(
        "SELECT amount_million FROM gross_operating_revenue_factors WHERE id = ?",
        (factor_id,),
    )
    if not rows:
        return None
    return rows[0][0]


def sum_amounts(amounts: List[Optional[float]]) -> float:
    """
   Utility function that takes a list of numbers (some may be None) and returns
    the sum of the non-None values.
    """
    return sum(a for a in amounts if a is not None)
