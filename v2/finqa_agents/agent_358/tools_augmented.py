import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location of the augmented SQLite DB

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a short-lived sqlite3 connection to the augmented synthetic DB."""
    return sqlite3.connect(db_path or DB_PATH)


# ---------------------------------------------------------------------------
# Public tool functions – each represents a single capability that an agent
# can invoke.  The design purposefully splits the retrieval path into multiple
# atomic calls so that solving the task requires a multi-hop reasoning chain.
# ---------------------------------------------------------------------------

def list_available_plans(db_path: str = DB_PATH) -> List[str]:
    """
    Return a list with the *names* of all benefit / pension plans present in
    the database.  Useful when the agent needs to discover the exact plan name
    before requesting its identifier.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT plan_name FROM plans ORDER BY plan_name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_plan_id(plan_name: str, db_path: str = DB_PATH) -> int:
    """
    Given the *exact* plan name (case-insensitive), return its internal numeric
    identifier.  Raises a ValueError if the plan is not found.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT plan_id
            FROM plans
            WHERE LOWER(plan_name) = LOWER(?)
            """,
            (plan_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Plan not found: {plan_name}")
        return int(row[0])
    finally:
        conn.close()


def list_asset_classes(category: Optional[str] = None, db_path: str = DB_PATH) -> List[str]:
    """
    List the *names* of all asset classes in the database.  If *category* is
    provided (e.g. "equity", "debt"), the list is filtered accordingly.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        sql = "SELECT asset_name FROM asset_classes"
        params: tuple = ()
        if category is not None:
            sql += " WHERE LOWER(category) = LOWER(?)"
            params = (category,)
        sql += " ORDER BY asset_name"
        cur.execute(sql, params)
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_asset_class_id(asset_name: str, db_path: str = DB_PATH) -> int:
    """
    Retrieve the internal numeric identifier for *asset_name* (case-insensitive).
    Raises ValueError if not found.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT asset_class_id
            FROM asset_classes
            WHERE LOWER(asset_name) = LOWER(?)
            """,
            (asset_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Asset class not found: {asset_name}")
        return int(row[0])
    finally:
        conn.close()


def get_allocation_percent(plan_id: int, year: int, asset_class_id: int, *, db_path: str = DB_PATH) -> float:
    """
    Return the allocation *percent* for the given combination of *plan_id*,
    *year* and *asset_class_id*.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT percent
            FROM plan_yearly_assets
            WHERE plan_id = ? AND year = ? AND asset_class_id = ?
            """,
            (plan_id, year, asset_class_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No allocation record for plan_id={plan_id}, year={year}, asset_class_id={asset_class_id}"
            )
        return float(row[0])
    finally:
        conn.close()


def calculate_percent_change(new_value: float, old_value: float) -> float:
    """
    Calculate the percentage change between *old_value* and *new_value* using
    the formula: (new − old) / old * 100.  Raises ZeroDivisionError if the old
    value is zero.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent change from a base value of zero.")
    return (new_value - old_value) / old_value * 100.0


# ---------------------------------------------------------------------------
# A couple of intentionally distracting / irrelevant helper tools
# ---------------------------------------------------------------------------

def get_market_index_level(index_symbol: str, record_date: str, db_path: str = DB_PATH) -> Optional[float]:
    """
    Fetch the closing price level for a market index on *record_date*.
    This is **not** required for the task but is published so that an agent
    which does not read the question carefully may waste calls here.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT closing_level
            FROM market_indices
            WHERE LOWER(index_symbol) = LOWER(?) AND record_date = ?
            """,
            (index_symbol, record_date),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])
    finally:
        conn.close()