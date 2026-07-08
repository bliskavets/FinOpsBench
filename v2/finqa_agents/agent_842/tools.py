import os
import sqlite3
from typing import List, Union

_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the synthetic finance SQLite DB."""
    # Open the DB in read-only mode to protect the fixture file.
    uri = f"file:{os.path.abspath(_DB_PATH)}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_contractual_categories() -> List[str]:
    """
    Return the list of obligation *categories* recorded in the contractual_obligations
    table, excluding the aggregate row named "total".  This tells an agent which
    specific obligation buckets (e.g. "purchase_obligations") are available for
    further querying.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT category
            FROM contractual_obligations
            WHERE category <> 'total'
            ORDER BY category
            """
        )
        rows = cur.fetchall()
    # rows is a list of 1-tuples
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_total_contractual_obligations() -> float:
    """
    Return the *total* amount (in millions of dollars) of all contractual
    obligations.  This is pulled from the special aggregate row where
    category == "total".
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT total_amount_millions
            FROM contractual_obligations
            WHERE category = 'total'
            """
        )
        row = cur.fetchone()
    if row is None:
        raise RuntimeError("Total obligations row not found in DB")
    return row[0]


# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def get_total_amount_for_category(category: str) -> Union[float, None]:
    """
    Given a *category* (e.g. "purchase_obligations"), return the associated total
    amount in millions of dollars.  If the category is not found the function
    returns None so the caller can decide how to proceed.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT total_amount_millions
            FROM contractual_obligations
            WHERE category = ?
            """,
            (category,),
        )
        row = cur.fetchone()
    return None if row is None else row[0]