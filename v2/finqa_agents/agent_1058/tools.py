import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

# -----------------------------------------------------------------------------
# Tool helpers (internal)
# -----------------------------------------------------------------------------

def _fetch_single_value(sql: str, params: tuple = ()):  # pylint: disable=invalid-name
    """Internal helper – execute *sql* expecting a single-row / single-column result."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows – check synthetic DB contents.")
        return row[0]
    finally:
        conn.close()

# -----------------------------------------------------------------------------
# Public tools – these will be exposed to the agent
# -----------------------------------------------------------------------------


def get_total_contractual_obligations() -> float:
    """Return the grand-total of all enforceable and legally binding contractual
    obligations (in millions of USD) disclosed in the scenario.

    This corresponds to the *payments due by period – TOTAL* amount in the
    obligations schedule.
    """
    sql = "SELECT total FROM obligations WHERE category = 'total'"
    return _fetch_single_value(sql)


def get_contractual_obligations_due_after_2023() -> float:
    """Return the portion of contractual obligations that the company expects to
    settle *after* fiscal 2023 (in millions of USD).

    In the source table this column is labeled "payments due by period
    thereafter".
    """
    sql = "SELECT thereafter FROM obligations WHERE category = 'total'"
    return _fetch_single_value(sql)
