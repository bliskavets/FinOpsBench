import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper (NOT exposed as a tool)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()):
    """Run a read-only query against the synthetic finance database and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_component_amount_thousands(component_name: str) -> int:
    """
    Return the amount (in thousands of U.S. dollars) that was allocated to a
    specific purchase price component.

    Parameters
    ----------
    component_name: str
        The name of the component to look up (e.g., "goodwill", "trade_name").

    Returns
    -------
    int
        The amount allocated to that component in thousands.  If the component
        does not exist, 0 is returned.
    """
    rows = _query_db(
        "SELECT amount_thousands FROM purchase_components WHERE component = ?",
        (component_name.lower(),),
    )
    return rows[0][0] if rows else 0


def get_estimated_purchase_price_thousands() -> int:
    """
    Return the total estimated purchase price of the transaction (in thousands
    of U.S. dollars) as recorded in the purchase_overview table.
    """
    rows = _query_db(
        "SELECT estimated_purchase_price_thousands FROM purchase_overview WHERE id = 1"
    )
    return rows[0][0]


def list_all_purchase_components() -> List[Tuple[str, int]]:
    """
    Return a full list of (component, amount) tuples for every line item that
    makes up the purchase price allocation.  Mostly useful for exploration.
    """
    return _query_db("SELECT component, amount_thousands FROM purchase_components")