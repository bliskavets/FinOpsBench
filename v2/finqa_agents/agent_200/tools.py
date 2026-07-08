import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Utility (internal) ---------------------------------------------------------
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH):
    """Return a sqlite3 connection (caller is responsible for closing it)."""
    return sqlite3.connect(db_path)

# ---------------------------------------------------------------------------
# TOOLING --------------------------------------------------------------------
# ---------------------------------------------------------------------------


def list_available_classifications() -> List[str]:
    """
    Return the distinct list of *classifications* that exist in the asset_items
    table (e.g. "current_asset", "noncurrent_asset", "liability", etc.).
    This is a helpful discovery-oriented tool that lets an agent know how the
    database categorises different balance-sheet items.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT classification FROM asset_items ORDER BY classification;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_asset_names_by_classification(classification: str) -> List[str]:
    """
    Given a classification (for instance "current_asset"), return the *names*
    of all asset_items that belong to that classification.

    Example:
        >>> get_asset_names_by_classification("current_asset")
        ["cash", "accounts receivable", "inventory", "other current assets"]
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT name FROM asset_items
        WHERE classification = ?
        ORDER BY id;
        """,
        (classification,),
    )
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def get_asset_amount_millions(asset_name: str) -> Union[int, None]:
    """
    Return the numeric amount (already expressed in *millions*) associated with
    the given asset name.  If the name is not present in the table, `None` is
    returned.

    Example:
        >>> get_asset_amount_millions("cash")
        116
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions FROM asset_items
        WHERE name = ?
        LIMIT 1;
        """,
        (asset_name,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None
