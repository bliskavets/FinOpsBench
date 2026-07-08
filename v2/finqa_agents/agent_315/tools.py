import sqlite3
from typing import List, Dict, Tuple

DB_PATH = "synthetic_finance.db"  # default name used by the db generator

###############################################################
# Helper – internal use (not exposed as a tool in __all__)
###############################################################

def _open_conn():
    return sqlite3.connect(DB_PATH)

###############################################################
# Public tools that the agent can invoke
###############################################################
__all__ = [
    "list_earnings_effect_clauses",
    "get_earnings_effect_numbers",
    "compute_tax_percentage",
]


def list_earnings_effect_clauses() -> List[str]:
    """Return a list of all clause identifiers that appear in the MD&A earnings-effects table.
    Example output: ["a", "b", "c", ...]
    The agent can subsequently query details for any of these clause IDs with other tools.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT clause_id FROM earnings_effects ORDER BY clause_id ASC;")
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_earnings_effect_numbers(clause_id: str) -> Dict[str, float]:
    """Fetch the numeric values for a specific clause.

    Parameters
    ----------
    clause_id : str
        A single-letter identifier such as "a", "b", etc.

    Returns
    -------
    dict
        {"before_tax": float, "after_tax": float}
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT before_tax, after_tax
              FROM earnings_effects
             WHERE clause_id = ?;
            """,
            (clause_id.lower(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Clause id '{clause_id}' not found.")
        before_tax, after_tax = row
        return {"before_tax": before_tax, "after_tax": after_tax}
    finally:
        conn.close()


def compute_tax_percentage(before_tax: float, after_tax: float) -> float:
    """Given earnings before and after tax (both in the same units), compute the
    effective tax percentage rounded to one decimal place.

    The formula used is:
        tax_rate = ((before_tax − after_tax) / before_tax) × 100
    """
    if before_tax == 0:
        raise ValueError("before_tax must not be zero when computing a percentage.")
    tax_amount = before_tax - after_tax
    pct = (tax_amount / before_tax) * 100.0
    return round(pct, 1)
