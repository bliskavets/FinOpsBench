import os
import sqlite3
from typing import List

"""
A lightweight toolset that provides abstracted access to the synthetic_finance.db
lease-payment information.  These tools purposely expose only high-level, task
relevant helpers instead of raw SQL so that an agent must compose multiple tool
calls (multi-hop reasoning) to arrive at the final answer.

Database: synthetic_finance.db (created by synthetic_db_generator.py)
Table schema (for reference):
    CREATE TABLE lease_payments(
        label TEXT PRIMARY KEY,
        amount_thousands INTEGER NOT NULL,
        category TEXT NOT NULL
    );
All numbers are stored “in thousands” exactly as they appear in the disclosure.
"""

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to run a read-only query against the sqlite DB."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Expected database at '{_DB_PATH}'. Did you run synthetic_db_generator.py?"
        )
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tool functions below.  Each is designed to be a single, self-contained
# call that an LLM-based agent can invoke through a ToolCallingAgent interface.
# ---------------------------------------------------------------------------

def list_lease_payment_labels(category: str = "operating") -> List[str]:
    """Return all time-bucket labels that have a lease-payment entry for `category`."""
    rows = _query_db(
        "SELECT label FROM lease_payments WHERE category = ? ORDER BY rowid;", (category,)
    )
    return [r[0] for r in rows]


def get_lease_payment_amount(label: str, category: str = "operating") -> int:
    """Return the lease-payment amount (in thousands) for the given `label` and `category`."""
    rows = _query_db(
        "SELECT amount_thousands FROM lease_payments WHERE label = ? AND category = ?;",
        (label, category),
    )
    if not rows:
        raise ValueError(f"No lease-payment row found for label='{label}', category='{category}'.")
    return rows[0][0]


def get_total_future_minimum_payments(category: str = "operating") -> int:
    """Convenience wrapper that returns the grand-total future minimum payments for `category`."""
    return get_lease_payment_amount("total future minimum lease payments", category)
