import sqlite3
from functools import lru_cache
from typing import List, Dict, Union

"""
Augmented Tools for the synthetic-finance environment
====================================================
These tools sit on top of the *augmented* version of the SQLite database
(`synthetic_finance.db`) produced by `synthetic_db_generator_augmented.py`.
They purposely expose only *business* concepts instead of raw SQL so that an
LLM agent must chain multiple tool invocations to solve the task.

Only a subset of the tools is required to obtain the correct answer, but a
larger set is offered to increase the branching factor of the search space.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to an agent)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_connection():
    """Return a cached SQLite connection (thread-safe for naïve concurrency)."""
    return sqlite3.connect(DB_PATH, check_same_thread=False)


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (usable by an agent)
# ---------------------------------------------------------------------------

def list_account_names() -> List[str]:
    """Return a list with the names of all general-ledger accounts available."""
    cur = _get_connection().cursor()
    cur.execute("SELECT account_name FROM accounts ORDER BY account_name;")
    return [row[0] for row in cur.fetchall()]


def get_account_id_by_name(account_name: str) -> int:
    """Given an account name, obtain its *internal* identifier.

    Args:
        account_name: Exact account name (case–insensitive).

    Returns:
        Integer id of the account.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT id FROM accounts WHERE lower(account_name) = lower(?);
        """,
        (account_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Account '{account_name}' not found.")
    return int(row[0])


def list_fiscal_years() -> List[int]:
    """Return all fiscal-year labels present in the DB (ascending)."""
    cur = _get_connection().cursor()
    cur.execute("SELECT fiscal_year FROM fiscal_years ORDER BY fiscal_year;")
    return [int(row[0]) for row in cur.fetchall()]


def get_transaction_amount(year: Union[int, str], txn_type: str, account_name: str) -> float:
    """Fetch the *amount* of a single transaction type for a given year & account.

    The `txn_type` must be one of: opening, addition, repair, closing.
    Values are expressed in *thousands* of dollars (same unit as the source).
    """
    valid_types = {"opening", "addition", "repair", "closing"}
    if txn_type not in valid_types:
        raise ValueError(f"Invalid txn_type '{txn_type}'. Allowed: {sorted(valid_types)}")

    account_id = get_account_id_by_name(account_name)
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT amount FROM warranty_reserve_transactions
         WHERE fiscal_year = ?
           AND account_id  = ?
           AND txn_type    = ?;
        """,
        (int(year), account_id, txn_type),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No {txn_type} transaction found for account '{account_name}' in {year}."
        )
    return float(row[0])


def compute_percentage_change(begin_balance: float, end_balance: float) -> str:
    """Utility function – format percentage change with one decimal & '%' sign."""
    if begin_balance == 0:
        raise ValueError("Beginning balance is zero; cannot compute percent change.")
    pct = round((end_balance - begin_balance) / begin_balance * 100, 1)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# Additional *noise* tools – not required for the correct answer but available
# ---------------------------------------------------------------------------

def get_total_sales_revenue(year: Union[int, str]) -> float:
    """Return the total revenue recorded in `sales_orders` for a given year.
    (Pure distractor – unrelated to the warranty-reserve calculation.)"""
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(revenue), 0) FROM sales_orders
         WHERE substr(order_date, 1, 4) = ?;
        """,
        (str(year),),
    )
    return float(cur.fetchone()[0])


def get_warranty_reserve_yearly_snapshot(year: Union[int, str]) -> Dict[str, float]:
    """Return a mini-ledger (txn_type → amount) for Warranty Reserve in `year`.
    While convenient, it still requires the user to extract the relevant
    numbers for further calculations, hence does not give the answer directly."""
    account_id = get_account_id_by_name("Warranty Reserve")
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT txn_type, amount
          FROM warranty_reserve_transactions
         WHERE fiscal_year = ? AND account_id = ?;
        """,
        (int(year), account_id),
    )
    rows = cur.fetchall()
    return {txn: float(amt) for txn, amt in rows}
