import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("synthetic_finance.db")

#######################################################################
# Helper layer (internal; not exposed as tools)                       #
#######################################################################

def _query_single_value(sql: str, params: tuple):
    """Return a single (scalar) value from the SQLite DB.

    The helper opens the connection in *read-only* mode, executes the
    query, fetches the first row and returns the first column. A
    RuntimeError is raised if the query yields no rows.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {DB_PATH.resolve()}. "
            "Run synthetic_db_generator.py first."
        )

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Requested datapoint not present in the database.")
        return row[0]
    finally:
        conn.close()

#######################################################################
# Public tools (visible to the agent)                                 #
#######################################################################

def get_asset_management_revenue(year: int) -> float:
    """Return the Asset-Management revenue (in millions of USD) for *year*.

    Parameters
    ----------
    year : int
        Calendar year whose Asset-Management revenue you need (e.g. 2009).

    Returns
    -------
    float
        Revenue for the specified year, expressed in **millions** of USD.
    """
    sql = "SELECT amount_mil FROM financial_metrics WHERE metric = ? AND year = ?;"
    return _query_single_value(sql, ("asset_management_revenue", year))


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Compute percentage change between *old_value* and *new_value*.

    The percentage change is calculated as::

        (new_value − old_value) / old_value × 100

    Both inputs must be non-zero real numbers.

    Returns
    -------
    float
        Percentage change from *old_value* to *new_value*, expressed as a
        positive or negative floating-point number (not a fraction).
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero for percentage computation")
    return (new_value - old_value) / old_value * 100.0