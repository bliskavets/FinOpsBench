import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Union

"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~~~
A richer tool layer that sits on top of the **augmented** synthetic database
(`synthetic_finance_augmented.db`).  The public surface deliberately encourages
multi-step reasoning by exposing *granular* accessors instead of high-level,
ready-made answers.

The tools are grouped conceptually but **every function listed in __all__ is
available to an agent**.  No direct SQL is exposed.

Database overview (see `synthetic_db_generator_augmented.py`):
    share_authorisations        – high-level board authorisations (mostly noise)
    repurchase_periods          – date range windows (period_id)
    repurchase_transactions     – line-item share buy-backs (txn_id)

The December-2018 period corresponds to period_id = 4, however agents must
*discover* that by traversing the schema (list → inspect → filter).
"""

# ---------------------------------------------------------------------------
# Configuration & helpers (internal – NOT exposed to the agent)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance_augmented.db")


def _get_conn() -> sqlite3.Connection:
    """Open the database in read-only / immutable mode (stateless tool calls)."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Augmented synthetic DB not found at '{_DB_PATH.resolve()}'. "
            "Make sure to run synthetic_db_generator_augmented.py first."
        )
    uri = f"file:{_DB_PATH.as_posix()}?immutable=1"
    return sqlite3.connect(uri, uri=True)


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetch_one(query: str, params: Tuple) -> Union[Tuple, None]:
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (exported) – These are visible to the agent
# ---------------------------------------------------------------------------

def list_repurchase_period_ids() -> List[int]:
    """Return **all** repurchase period identifiers in ascending order."""
    rows = _fetch_all("SELECT id FROM repurchase_periods ORDER BY id ASC")
    return [row[0] for row in rows]


def get_period_label(period_id: int) -> str:
    """Return the human-readable label for *period_id*."""
    row = _fetch_one("SELECT label FROM repurchase_periods WHERE id = ?", (period_id,))
    if row is None:
        raise ValueError(f"Unknown period_id {period_id}")
    return row[0]


def get_authorisation_id(period_id: int) -> int:
    """Given a repurchase period, return the **authorisation_id** it utilises.

    This is largely irrelevant to the target question but can serve as a
    distractor for naïve agents.
    """
    row = _fetch_one(
        "SELECT authorisation_id FROM repurchase_periods WHERE id = ?",
        (period_id,),
    )
    if row is None:
        raise ValueError(f"Unknown period_id {period_id}")
    return row[0]


# --- Transaction-level helpers ------------------------------------------------

def list_transaction_ids(period_id: int) -> List[int]:
    """Return the list of **transaction IDs** executed within *period_id*."""
    rows = _fetch_all(
        "SELECT id FROM repurchase_transactions WHERE period_id = ? ORDER BY id ASC",
        (period_id,),
    )
    return [row[0] for row in rows]


def get_transaction_type(txn_id: int) -> str:
    """Return the txn_type (\"public\" or \"tax_withhold\") for *txn_id*."""
    row = _fetch_one(
        "SELECT txn_type FROM repurchase_transactions WHERE id = ?", (txn_id,)
    )
    if row is None:
        raise ValueError(f"Unknown txn_id {txn_id}")
    return row[0]


def get_transaction_shares(txn_id: int) -> int:
    """Return the number of shares involved in *txn_id*."""
    row = _fetch_one(
        "SELECT shares FROM repurchase_transactions WHERE id = ?", (txn_id,)
    )
    if row is None:
        raise ValueError(f"Unknown txn_id {txn_id}")
    return row[0]


def get_transaction_price(txn_id: int) -> float:
    """Return the price per share (USD) paid in *txn_id*."""
    row = _fetch_one(
        "SELECT price_per_share FROM repurchase_transactions WHERE id = ?", (txn_id,)
    )
    if row is None:
        raise ValueError(f"Unknown txn_id {txn_id}")
    return row[0]

# --- Convenience aggregators --------------------------------------------------

def get_total_shares_for_period(period_id: int, *, txn_type: str = None) -> int:
    """Aggregate the number of shares for a period.

    Args:
        period_id: Target repurchase period.
        txn_type : If provided (\"public\" / \"tax_withhold\"), the total only
                    covers that subset.  If None, **all** transactions are
                    included.
    """
    if txn_type is None:
        query = "SELECT SUM(shares) FROM repurchase_transactions WHERE period_id = ?"
        params = (period_id,)
    else:
        query = (
            "SELECT SUM(shares) FROM repurchase_transactions "
            "WHERE period_id = ? AND txn_type = ?"
        )
        params = (period_id, txn_type)
    row = _fetch_one(query, params)
    return row[0] or 0


def get_weighted_avg_price_for_period(period_id: int) -> float:
    """Compute the weighted-average price for *period_id* across *all* txns."""
    rows = _fetch_all(
        "SELECT shares, price_per_share FROM repurchase_transactions WHERE period_id = ?",
        (period_id,),
    )
    if not rows:
        raise ValueError(f"No transactions for period_id {period_id}")
    total_value = sum(shares * price for shares, price in rows)
    total_shares = sum(shares for shares, _ in rows)
    return total_value / total_shares


# --- Authorisation-centric distractors ---------------------------------------

def list_authorisation_ids() -> List[int]:
    """Return all *authorisation* identifiers.  (Irrelevant to the key answer)."""
    rows = _fetch_all("SELECT id FROM share_authorisations ORDER BY id ASC")
    return [row[0] for row in rows]


def get_authorisation_amount_millions(auth_id: int) -> float:
    """Return the authorised dollar value (in millions) for *auth_id*."""
    row = _fetch_one(
        "SELECT amount_millions FROM share_authorisations WHERE id = ?", (auth_id,)
    )
    if row is None:
        raise ValueError(f"Unknown authorisation id {auth_id}")
    return row[0]


# ---------------------------------------------------------------------------
# Public export list (used by the agentic runtime for auto-registration)
# ---------------------------------------------------------------------------
__all__ = [
    # Period discovery
    "list_repurchase_period_ids",
    "get_period_label",
    "get_authorisation_id",
    # Transaction discovery
    "list_transaction_ids",
    "get_transaction_type",
    "get_transaction_shares",
    "get_transaction_price",
    # Aggregations / helpers
    "get_total_shares_for_period",
    "get_weighted_avg_price_for_period",
    # Authorisation distractions
    "list_authorisation_ids",
    "get_authorisation_amount_millions",
]
