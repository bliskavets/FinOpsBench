"""tools_augmented.py
===================================
Extended tool-set that works against the *augmented* synthetic finance
SQLite database created by `synthetic_db_generator_augmented.py`.

The tools are intentionally designed so that an agent needs to perform
multiple steps (look-up bucket labels ➜ translate to bucket IDs ➜ fetch
payment amounts ➜ obtain grand total ➜ compute ratio) in order to answer
our target question.

Several additional – irrelevant – tools are exposed as potential
"distractions" so that chain-of-thought evaluation can examine whether
an agent learns to ignore them.
"""

from typing import List, Dict, Any
import sqlite3

DB_PATH = "synthetic_finance.db"  # default output name of the DB generator

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _get_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the augmented DB."""
    uri = f"file:{DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Core tools – needed for the correct multi-hop plan                          #
###############################################################################

def list_payment_buckets() -> List[str]:
    """Return all time-bucket labels that exist (e.g. '2017', '2022 and thereafter')."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT bucket FROM payment_buckets ORDER BY bucket")
    buckets = [row[0] for row in cur.fetchall()]
    conn.close()
    return buckets


def bucket_label_to_id(bucket_label: str) -> int:
    """Translate a bucket label into its internal integer ID."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM payment_buckets WHERE bucket = ?", (bucket_label,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown bucket label: {bucket_label}")
    return row[0]


def get_sponsorship_payment(bucket_id: int, payment_type: str = "minimum") -> int:
    """Fetch the sponsorship payment amount (in thousands USD) for a bucket ID / payment type."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_thousands
        FROM sponsorship_payments
        WHERE bucket_id = ? AND payment_type = ?
        """,
        (bucket_id, payment_type),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No payment of type '{payment_type}' found for bucket_id {bucket_id}"
        )
    return row[0]


def get_total_minimum_sponsorship_payments() -> int:
    """Return the grand total disclosed for minimum sponsorship payments (in thousands USD)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM totals WHERE total_key = 'minimum_sponsorship_payments_total'"
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise RuntimeError("Total for minimum sponsorship payments not found in DB")
    return row[0]

###############################################################################
# Extra (distractor) tools – *not* needed to solve the main task              #
###############################################################################

def get_incentive_payment(bucket_label: str) -> int:
    """Return the incentive-type payment for a given bucket label (irrelevant for the task)."""
    bucket_id = bucket_label_to_id(bucket_label)
    return get_sponsorship_payment(bucket_id, payment_type="incentive")


def list_all_contracts() -> List[Dict[str, Any]]:
    """Return a list of all contracts stored in the noisy 'contracts' table."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT athlete_name, sport, start_year, end_year, guaranteed_fee_thousands
        FROM contracts
        """
    )
    results = [
        {
            "athlete_name": r[0],
            "sport": r[1],
            "start_year": r[2],
            "end_year": r[3],
            "guaranteed_fee_thousands": r[4],
        }
        for r in cur.fetchall()
    ]
    conn.close()
    return results


def get_total_incentive_sponsorship_payments() -> int:
    """Return the (irrelevant) total of incentive-type sponsorship payments (decoy)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM totals WHERE total_key = 'incentive_sponsorship_payments_total'"
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise RuntimeError("Total for incentive payments not found – DB inconsistent")
    return row[0]
