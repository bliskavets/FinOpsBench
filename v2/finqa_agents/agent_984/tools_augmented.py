"""
Tools for interacting with the augmented synthetic finance database.
Each public function is a *tool* that an agent can call.  The real SQLite
schema is hidden behind a small collection of focused helpers so that the
LLM works with finance-domain concepts instead of raw SQL.

All share and dollar amounts follow the conventions used in the data-model:
• shares are expressed in *millions of shares*
• dollar figures are expressed in *millions of US-dollars*
"""

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: tuple = (), col: int = 0):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[col]

# ---------------------------------------------------------------------------
# PUBLIC TOOLS ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def find_program_id(program_name: str) -> Optional[int]:
    """Return the internal identifier of a share-repurchase programme whose
    *name* exactly matches `program_name`.  Returns None if no such programme
    exists.
    """
    q = "SELECT program_id FROM programs WHERE name = ? LIMIT 1;"
    return _fetchone(q, (program_name,), 0)


def list_repurchase_transaction_ids(program_id: int, *, end_date: str) -> List[int]:
    """Return the *txn_id* values of every repurchase transaction that belongs
    to `program_id` whose `txn_date` is **≤ end_date** (ISO yyyy-mm-dd).
    The transactions are sorted ascending by date.
    """
    q = (
        "SELECT txn_id FROM repurchase_transactions "
        "WHERE program_id = ? AND txn_date <= ? ORDER BY txn_date ASC;"
    )
    rows = _fetchall(q, (program_id, end_date))
    return [r[0] for r in rows]


def get_transaction_totals(txn_id: int) -> Tuple[float, float]:
    """Given a *txn_id*, return a tuple (shares_mil, dollars_mil) representing
    the number of shares repurchased and the cash spent for that single
    transaction.  Units: millions.
    """
    q = (
        "SELECT shares_repurchased_mil, dollars_spent_mil "
        "FROM repurchase_transactions WHERE txn_id = ? LIMIT 1;"
    )
    row = _fetchone(q, (txn_id,), col=None)
    if row is None:
        raise ValueError(f"Transaction id {txn_id} does not exist")
    return row  # type: ignore — we know the tuple shape


def sum_shares_before(program_id: int, *, end_date: str) -> float:
    """Return the cumulative *shares* (in millions) repurchased under
    `program_id` **up to and including** `end_date`.
    """
    q = (
        "SELECT SUM(shares_repurchased_mil) FROM repurchase_transactions "
        "WHERE program_id = ? AND txn_date <= ?;"
    )
    total = _fetchone(q, (program_id, end_date))
    return float(total or 0.0)


def sum_dollars_before(program_id: int, *, end_date: str) -> float:
    """Return the cumulative *dollars spent* (in millions) repurchasing shares
    under `program_id` **up to and including** `end_date`.
    """
    q = (
        "SELECT SUM(dollars_spent_mil) FROM repurchase_transactions "
        "WHERE program_id = ? AND txn_date <= ?;"
    )
    total = _fetchone(q, (program_id, end_date))
    return float(total or 0.0)

# ------------------------- Distraction / auxiliary tools --------------------

def get_authorised_amount(program_name: str) -> Optional[float]:
    """Return the board-authorised dollar limit (in millions) for the specified
    share-repurchase programme.  *Not needed to answer the focal question but
    potentially useful for broader analysis.*
    """
    q = "SELECT authorised_amount_mil FROM programs WHERE name = ? LIMIT 1;"
    return _fetchone(q, (program_name,), 0)


def list_dividend_history(start_date: str, end_date: str) -> List[Tuple[str, str, float]]:
    """Return tuples (record_date, payment_date, dividend_per_share) for cash
    dividends whose record_date lies between the two supplied dates.
    Irrelevant to the repurchase price question – deliberately present as
    potential distraction.
    """
    q = (
        "SELECT record_date, payment_date, dividend_per_share FROM dividend_history "
        "WHERE record_date BETWEEN ? AND ? ORDER BY record_date ASC;"
    )
    return _fetchall(q, (start_date, end_date))
