import os
import sqlite3
from typing import List, Dict, Optional

"""
Augmented set of *tool functions* that sit on top of the richer database
created by ``synthetic_db_generator_augmented.py``.

These helpers purposely expose the data in smaller granularity pieces so an
agent has to chain multiple tool calls in order to arrive at the answer.  Raw
SQL access is **not** provided.

The SQLite file location is discovered via the environment variable
``SYNTHETIC_FINANCE_DB`` and defaults to ``synthetic_finance.db``.
"""

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _connect():
    """Open a *read-only* SQLite connection (auto-commit disabled)."""
    # Even though SQLite's `uri=true&mode=ro` could be used, many agents run
    # under older Python builds where the flag parsing is shaky; therefore a
    # regular connection is opened and ONLY read statements are executed via
    # these helpers.
    return sqlite3.connect(_DB_PATH)

# ---------------------------------------------------------------------------
#  Tool 1 – locate an acquisition and return basic metadata
# ---------------------------------------------------------------------------

def get_acquisition_info(company_name: str) -> Optional[Dict[str, str]]:
    """Return a dictionary with basic information about an acquisition.

    Keys returned:
        id                (int)   – internal primary key
        company_name      (str)
        acquisition_date  (str)   – ISO-8601 date
        segment           (str)   – reporting segment (may be NULL)
        purchase_price_mil(float) – total consideration (noise – not required)

    ``None`` is returned if *company_name* is not found (case-insensitive).
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, company_name, acquisition_date, segment, purchase_price_mil
        FROM acquisitions
        WHERE LOWER(company_name) = LOWER(?)
        """,
        (company_name,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None

    return {
        "id": int(row[0]),
        "company_name": row[1],
        "acquisition_date": row[2],
        "segment": row[3],
        "purchase_price_mil": None if row[4] is None else float(row[4]),
    }


# ---------------------------------------------------------------------------
#  Tool 2 – list ALL asset line items for a given acquisition_id
# ---------------------------------------------------------------------------

def list_assets_for_acquisition(acquisition_id: int) -> List[Dict[str, str]]:
    """Return every asset line (category, amount, classification).

    Each element of the list contains:
        category_name     (str)
        classification    (str)  – high-level bucket such as "tangible_non_current"
        amount_mil        (float)

    The agent may use this to discover which classification corresponds to
    hard assets.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ac.category_name, ac.classification, a.amount_mil
        FROM assets AS a
        JOIN asset_categories AS ac ON ac.id = a.category_id
        WHERE a.acquisition_id = ?
        ORDER BY a.id
        """,
        (acquisition_id,),
    )
    rows = cur.fetchall()
    conn.close()

    return [
        {
            "category_name": r[0],
            "classification": r[1],
            "amount_mil": float(r[2]),
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
#  Tool 3 – supply available classification labels (vocabulary helper)
# ---------------------------------------------------------------------------

def list_all_asset_classifications() -> List[str]:
    """Return the set of distinct *classification* values in the database."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT classification FROM asset_categories ORDER BY classification;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
#  Tool 4 – get total asset dollars for a specific acquisition (all categories)
# ---------------------------------------------------------------------------

def get_total_assets_mil(acquisition_id: int) -> float:
    """Aggregate the *entire* asset fair-value for the acquisition (in $ millions)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(amount_mil) FROM assets WHERE acquisition_id = ?
        """,
        (acquisition_id,),
    )
    val = cur.fetchone()[0] or 0.0
    conn.close()
    return float(val)


# ---------------------------------------------------------------------------
#  Tool 5 – sum assets by *classification* (e.g., tangible_non_current)
# ---------------------------------------------------------------------------

def get_assets_total_by_classification(acquisition_id: int, classification: str) -> float:
    """Return the total (in $ millions) for assets that share the given classification."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(a.amount_mil)
        FROM assets AS a
        JOIN asset_categories AS ac ON ac.id = a.category_id
        WHERE a.acquisition_id = ? AND ac.classification = ?
        """,
        (acquisition_id, classification),
    )
    val = cur.fetchone()[0] or 0.0
    conn.close()
    return float(val)


###############################################################################
#  Public export list – used by the agent loader to auto-discover callable APIs
###############################################################################
__all__ = [
    "get_acquisition_info",
    "list_assets_for_acquisition",
    "list_all_asset_classifications",
    "get_total_assets_mil",
    "get_assets_total_by_classification",
]
