import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"


def _query_single_amount(description_keyword: str) -> float:
    """Internal helper that fetches the *amount* for the first row whose description
    contains the given keyword (case-insensitive). Raises ValueError if nothing found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM fraud_accrual_activity
        WHERE LOWER(description) LIKE '%' || LOWER(?) || '%'
        LIMIT 1;
        """,
        (description_keyword,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No row containing '{description_keyword}' found in fraud_accrual_activity table.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Publicly exposed TOOL functions (these will be available to an agent)
# ---------------------------------------------------------------------------

def get_beginning_balance() -> float:
    """Return the beginning balance (May 31, 2012) of the accrual for fraud losses.

    Output: Positive float representing the dollar amount in thousands.
    """
    return _query_single_amount("balance at may 31 2012")


def get_total_adjustments() -> float:
    """Return the total *adjustments* that were recorded against the accrual.

    The value can be negative (a reduction of the accrual).
    Output: Float representing the dollar amount in thousands (can be negative).
    """
    return _query_single_amount("adjustments")


def compute_percentage(numerator: float, denominator: float, decimal_places: int = 1) -> float:
    """Compute (numerator / denominator) * 100 and round to the desired decimal places.

    Useful for turning two raw amounts into a percentage figure.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage computation cannot be zero.")
    return round(abs(numerator) / abs(denominator) * 100, decimal_places)


# A utility tool that may be handy for agents that prefer to see the whole table ---------------

def list_all_fraud_accrual_lines() -> List[Dict[str, float]]:
    """Return every line from the fraud_accrual_activity table.

    Output: List of dictionaries, each with keys `description` and `amount`.
    This auxiliary tool is *not* required to answer the main question but could
    help an agent gather context.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT description, amount FROM fraud_accrual_activity;")
    data = [{"description": desc, "amount": amt} for desc, amt in cur.fetchall()]
    conn.close()
    return data


__all__ = [
    "get_beginning_balance",
    "get_total_adjustments",
    "compute_percentage",
    "list_all_fraud_accrual_lines",
]