import os
import sqlite3
from typing import List, Dict, Optional, Any

"""tools_augmented.py
A richer set of tool abstractions that sit on top of the *augmented* version
of the synthetic_finance.db database.  The helper surface is intentionally
larger than what is strictly necessary to derive the final answer so that an
agent has to decide which calls (and in which order) are useful.

All amounts are expressed *in thousands of USD* exactly as stored in the DB.
"""

###############################################################################
# ---------------------------  GLOBAL CONSTANTS  --------------------------- #
###############################################################################

DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")

###############################################################################
# ------------------------  LOW-LEVEL HELPER UTILS  ------------------------ #
###############################################################################

def _query_all(sql: str, params: tuple = ()) -> List[tuple]:
    """Run a SELECT *query* and return every row as a raw tuple list."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _query_one(sql: str, params: tuple = ()):  # type: ignore[override]
    """Run a SELECT … LIMIT 1 and return the first column of the first row."""
    rows = _query_all(sql, params)
    if not rows:
        raise ValueError("No data returned for given parameters.")
    return rows[0][0]

###############################################################################
# ------------------------------  PUBLIC TOOLS ----------------------------- #
###############################################################################

# 1. Navigation helpers ------------------------------------------------------

def list_all_transactions() -> List[str]:
    """Return the *names* of every transaction stored in the DB (sorted)."""
    sql = "SELECT name FROM transactions ORDER BY name;"
    return [row[0] for row in _query_all(sql)]


def get_transaction_id(transaction_name: str) -> int:
    """Return the internal numeric ID for a given transaction name."""
    sql = "SELECT id FROM transactions WHERE name = ?;"
    return int(_query_one(sql, (transaction_name,)))

# 2. Consideration component helpers ----------------------------------------

def list_components(transaction_id: int) -> List[Dict[str, Any]]:
    """Return *all* consideration components for one transaction.

    Each dict contains:
        id, component_type, component_subtype, payment_timing, amount_thousands
    """
    sql = (
        "SELECT id, component_type, component_subtype, payment_timing, amount_thousands "
        "FROM consideration_components WHERE transaction_id = ? ORDER BY id;"
    )
    rows = _query_all(sql, (transaction_id,))
    keys = [
        "id",
        "component_type",
        "component_subtype",
        "payment_timing",
        "amount_thousands",
    ]
    return [dict(zip(keys, row)) for row in rows]


def sum_components_amount(
    transaction_id: int,
    component_type: Optional[str] = None,
    payment_timing: Optional[str] = None,
) -> int:
    """Aggregate amount_thousands for matching components.

    Filters are optional.  If *component_type* is provided, the sum will only
    include rows where component_type matches.  Similarly for *payment_timing*.
    """
    clauses = ["transaction_id = ?"]
    params: List[Any] = [transaction_id]
    if component_type is not None:
        clauses.append("component_type = ?")
        params.append(component_type)
    if payment_timing is not None:
        clauses.append("payment_timing = ?")
        params.append(payment_timing)
    where = " AND ".join(clauses)
    sql = f"SELECT COALESCE(SUM(amount_thousands), 0) FROM consideration_components WHERE {where};"
    return int(_query_one(sql, tuple(params)))

# 3. Payments & parties (noise or advanced use) -----------------------------

def get_parties(transaction_id: int, role: Optional[str] = None) -> List[str]:
    """Return the list of party names for a transaction.  Optional role filter."""
    clauses = ["transaction_id = ?"]
    params: List[Any] = [transaction_id]
    if role is not None:
        clauses.append("role = ?")
        params.append(role)
    where = " AND ".join(clauses)
    sql = f"SELECT party_name FROM transaction_parties WHERE {where} ORDER BY party_name;"
    return [row[0] for row in _query_all(sql, tuple(params))]


def list_payment_schedule(component_id: int) -> List[Dict[str, Any]]:
    """Return the individual payment schedule rows for one consideration component."""
    sql = (
        "SELECT id, due_date, amount_thousands, paid_flag "
        "FROM payments_schedule WHERE component_id = ? ORDER BY due_date;"
    )
    rows = _query_all(sql, (component_id,))
    keys = ["id", "due_date", "amount_thousands", "paid_flag"]
    return [dict(zip(keys, row)) for row in rows]

# 4. Generic math helper -----------------------------------------------------

def compute_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Return `numerator / denominator` as a percentage string rounded to *decimals*."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    pct = numerator / denominator * 100
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)
