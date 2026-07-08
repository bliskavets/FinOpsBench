import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # every tool will open a short–lived read-only connection


def _fetch_one(query: str, params: tuple):
    """Internal helper to reduce boiler-plate DB reads."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return row


# ---------------------------------------------------------------------------
# Primary tools the agent can call
# ---------------------------------------------------------------------------

def get_component_amount(acquisition_id: int, component_name: str) -> float:
    """
    Return the numerical amount (in thousands) for a specific component that
    belongs to a particular acquisition.  The *component_name* argument must
    match the name used in the accounting schedule (e.g., "goodwill",
    "total_purchase_consideration", etc.).
    """
    row = _fetch_one(
        """
        SELECT amount
        FROM acquisition_components
        WHERE acquisition_id = ? AND LOWER(component_name) = LOWER(?)
        """,
        (acquisition_id, component_name),
    )
    if row is None:
        raise ValueError(f"Component '{component_name}' not found for acquisition {acquisition_id}.")
    return float(row[0])


def list_components_for_acquisition(acquisition_id: int) -> List[Dict[str, float]]:
    """
    Return a list with every component and its amount for the given acquisition.
    This can be useful when the caller does not remember exact component names
    and wants to explore what is available.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            """
            SELECT component_name, amount
            FROM acquisition_components
            WHERE acquisition_id = ?
            ORDER BY component_name
            """,
            (acquisition_id,),
        )
        rows = cur.fetchall()
    finally:
        conn.close()
    return [{"component_name": r["component_name"], "amount": float(r["amount"])} for r in rows]


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """
    Calculate what percentage *numerator* represents of *denominator* and return
    a string formatted with the requested number of *decimals*, including the
    percent sign. Example: 0.397 -> "39.7%" if decimals=1.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot calculate percentage.")
    pct = (numerator / denominator) * 100
    fmt = "{pct:." + str(decimals) + "f}%"
    return fmt.format(pct=pct)
