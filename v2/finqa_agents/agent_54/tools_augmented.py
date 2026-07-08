import sqlite3
from typing import List, Optional

"""
Augmented tool-set for interacting with the richer synthetic_finance.db that is
produced by **synthetic_db_generator_augmented.py**.  Every public function
below is intended to be a *tool* that an autonomous agent can call.  The goal
is to expose only very small, domain-specific pieces of the full SQL surface so
that the agent must compose several tool invocations in order to arrive at the
final answer.

IMPORTANT: none of the tools give percentages directly.  An agent has to fetch
FIFO and LIFO balances separately and then compute the percentage difference on
its own.
"""

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper (NOT visible to the agent)
# ---------------------------------------------------------------------------

def _execute_scalar(query: str, params: tuple = ()) -> Optional[int]:
    """Run *query* with *params* and return the first column of the first row."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def _execute_list(query: str, params: tuple = ()) -> List[tuple]:
    """Run *query* with *params* and return **all** rows."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def search_company_names(keyword: str) -> List[int]:
    """Return a list of company-IDs whose *name* contains the given keyword.

    Parameters
    ----------
    keyword : str
        A case-insensitive substring to search for.

    Returns
    -------
    List[int]
        A list of integer IDs.  Empty list if nothing matched.
    """
    rows = _execute_list(
        """
        SELECT id FROM company
        WHERE lower(name) LIKE '%' || lower(?) || '%'
        ORDER BY id
        """,
        (keyword,),
    )
    return [row[0] for row in rows]


def get_company_name(company_id: int) -> str:
    """Return the exact company name for a given *company_id*."""
    name = _execute_scalar("SELECT name FROM company WHERE id = ?", (company_id,))
    if name is None:
        raise ValueError(f"No company with id={company_id} found")
    return str(name)


def get_valuation_method_id(method_name: str) -> int:
    """Return the ID associated with a valuation method label (e.g., "FIFO")."""
    mid = _execute_scalar(
        "SELECT id FROM valuation_method WHERE lower(name) = lower(?)", (method_name,)
    )
    if mid is None:
        raise ValueError(f"Valuation method '{method_name}' not recognised")
    return int(mid)


def get_inventory_balance(company_id: int, year: int, method_id: int) -> int:
    """Return the inventory *balance* (in USD thousands) for the given tuple.

    An error is thrown if the row does not exist because the agent should be
    explicit about which company / year / valuation it is querying.
    """
    bal = _execute_scalar(
        """
        SELECT balance FROM inventory_balance
        WHERE company_id = ? AND year = ? AND method_id = ?
        """,
        (company_id, year, method_id),
    )
    if bal is None:
        raise ValueError(
            f"No inventory balance for company_id={company_id}, year={year}, method_id={method_id}"
        )
    return int(bal)


def get_lifo_adjustment_amount(company_id: int, year: int) -> Optional[int]:
    """(Decoy) Return the raw LIFO adjustment *amount* (LIFO − FIFO) for the tuple.

    This is *not* the percentage asked for in the task but a careless agent
    might confuse it with the correct answer.
    """
    return _execute_scalar(
        "SELECT adjustment FROM lifo_adjustment WHERE company_id = ? AND year = ?",
        (company_id, year),
    )


def list_supported_valuation_methods() -> List[str]:
    """Return a list of all valuation method labels available in the DB."""
    rows = _execute_list("SELECT name FROM valuation_method ORDER BY id")
    return [row[0] for row in rows]
