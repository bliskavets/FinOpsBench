import sqlite3
from typing import List, Tuple, Dict, Any

"""
Toolset for the AUGMENTED synthetic finance database created by
`synthetic_db_generator_augmented.py`.

Unlike the minimal toolset, an analyst now has to work with *IDs* that
represent periods and payment-components.  High-level helpers expose the
catalogues of valid labels so the user can discover which IDs to use, but
fetching the numeric amounts requires a secondary translation step.  This
creates a mandatory multi-hop reasoning chain (label ➜ id ➜ amount).

All amounts are stored in whole U.S. Dollars.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# INTERNAL HELPERS
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple[Any, ...]]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Tuple[Any, ...]:
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("No data returned for query: " + query)
    return rows[0]

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (These are the functions the agent can call)
# ---------------------------------------------------------------------------

def list_available_period_labels() -> List[str]:
    """Return every human-readable period label contained in the DB."""
    rows = _fetchall("SELECT label FROM periods ORDER BY label")
    return [r[0] for r in rows]


def get_period_id(label: str) -> int:
    """Translate a period *label* (e.g. "2010") into its internal numeric ID."""
    row = _fetchone("SELECT period_id FROM periods WHERE label = ?", (label,))
    return int(row[0])


def list_payment_components() -> List[str]:
    """Return the set of component names that exist in the payments dimension."""
    rows = _fetchall("SELECT name FROM payment_components ORDER BY name")
    return [r[0] for r in rows]


def get_component_id(name: str) -> int:
    """Translate a component *name* (e.g. "operating_leases") into its ID."""
    row = _fetchone(
        "SELECT component_id FROM payment_components WHERE name = ?", (name,)
    )
    return int(row[0])


def get_amount(period_id: int, component_id: int) -> int:
    """
    Fetch the monetary amount for a given (period, component) combination.

    Parameters
    ----------
    period_id : int
        Numeric identifier obtained via `get_period_id()`.
    component_id : int
        Numeric identifier obtained via `get_component_id()`.
    """
    row = _fetchone(
        """
        SELECT amount
        FROM period_component_amt
        WHERE period_id = ? AND component_id = ?
        """,
        (period_id, component_id),
    )
    return int(row[0])

# ---------------------------------------------------------------------------
# DISTRACTOR / SUPPLEMENTARY TOOLS (They look useful but are irrelevant)
# ---------------------------------------------------------------------------

def sum_all_components_for_period(label: str) -> int:
    """Return the arithmetic sum of *all* components for a period label."""
    pid = get_period_id(label)
    rows = _fetchall(
        "SELECT amount FROM period_component_amt WHERE period_id = ?", (pid,)
    )
    return sum(r[0] for r in rows)


def get_random_archived_amount() -> int:
    """Give a totally irrelevant archived amount (potential distraction)."""
    # hard-coded to an irrelevant row from the augmented DB
    pid = get_period_id("archived_total")
    cid = get_component_id("total")
    return get_amount(pid, cid)

# ---------------------------------------------------------------------------
# Registry for the agent framework
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_period_labels,
    get_period_id,
    list_payment_components,
    get_component_id,
    get_amount,
    # below are supplementary / potentially distracting
    sum_all_components_for_period,
    get_random_archived_amount,
]

__all__ = [
    "list_available_period_labels",
    "get_period_id",
    "list_payment_components",
    "get_component_id",
    "get_amount",
    "sum_all_components_for_period",
    "get_random_archived_amount",
    "TOOLS",
]