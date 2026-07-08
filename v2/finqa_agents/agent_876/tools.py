import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"

###############################################################################
# Tool helpers (internal – NOT part of the public tool surface)              #
###############################################################################

def _query_single_value(query: str, params: tuple = ()) -> float:
    """Internal helper that executes a scalar query against the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("Requested data not found in the synthetic database")
    return float(row[0])

###############################################################################
# Publicly exposed tools                                                     #
###############################################################################

def list_obligation_categories() -> List[str]:
    """Return a list with the names of all contractual-obligation categories.

    Example return value:
        ["long-term debt", "fixed rate interest", ...]
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT item FROM contractual_obligations WHERE item <> 'total'")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_total_amount_for_obligation(item_name: str) -> float:
    """Return the aggregate dollar amount (in millions) for a given obligation.

    The caller must pass the *exact* category name as it appears in the list
    returned by `list_obligation_categories()`.
    """
    return _query_single_value(
        "SELECT total_amount FROM contractual_obligations WHERE item = ?",
        (item_name.lower(),),
    )


def get_grand_total_contractual_obligations() -> float:
    """Return the grand total of all contractual obligations (in millions)."""
    return _query_single_value(
        "SELECT total_amount FROM contractual_obligations WHERE item = 'total'"
    )
