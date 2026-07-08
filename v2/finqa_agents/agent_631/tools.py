import os
import sqlite3
from typing import List, Tuple

"""
This file defines high-level helper functions ("tools") that an agent can call
in order to gather information about the purchase-price allocation stored in the
synthetic_finance.db SQLite database.  These helpers deliberately hide SQL from
an LLM agent and instead expose focused, human-readable actions.

Each public function is meant to be used as a tool.  All tools are pure (they do
not modify the database) and return simple Python types so that they are easy to
consume from an LLM environment.
"""

# Allow the database location to be overridden via an environment variable so
# that the same code works for both the simple and the augmented environment.
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

###############################################################################
# Internal helpers                                                             #
###############################################################################

def _fetch_one(query: str, params: Tuple) -> float:
    """Low-level helper: run a query that should return exactly one numeric row."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Expected SQLite database at '{DB_PATH}' but the file does not exist."
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no rows – are you sure the component exists?")
    return float(row[0])

###############################################################################
# Public tool functions                                                       #
###############################################################################

def get_allocation_amount(component_name: str) -> float:
    """Return the dollar amount assigned to a specific component in the purchase-price allocation.

    Parameters
    ----------
    component_name: str
        The name of the allocation component (for example, "goodwill" or
        "estimated purchase price").  The match is case-insensitive.

    Returns
    -------
    float
        The amount (in the same units as stored in the database, i.e. thousands
        of dollars).
    """
    return _fetch_one(
        "SELECT amount FROM purchase_price_allocation WHERE LOWER(component)=LOWER(?)",
        (component_name,),
    )

def list_allocation_components() -> List[str]:
    """Return a list of all component names present in the purchase-price allocation."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Expected SQLite database at '{DB_PATH}' but the file does not exist."
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT component FROM purchase_price_allocation ORDER BY component ASC;")
    components = [row[0] for row in cur.fetchall()]
    conn.close()
    return components
