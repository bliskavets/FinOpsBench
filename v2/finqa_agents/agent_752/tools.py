import sqlite3
from pathlib import Path
from typing import List, Union

# -----------------------------------------------------------------------------
# Tooling layer (initial version)
# -----------------------------------------------------------------------------
# These helper functions provide *restricted* access to the underlying SQLite
# database.  They purposefully expose only high-level business concepts rather
# than arbitrary SQL queries so that an agent has to select and combine the
# right tools in order to solve the task.
# -----------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _open_conn():
    """Open a read-only SQLite connection to the finance DB."""
    # URI format is used to enforce read-only mode; this prevents accidental
    # writes and keeps the environment deterministic.
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# Public tools
# -----------------------------------------------------------------------------

def list_cash_flow_categories() -> List[str]:
    """Return a list of all cash-flow categories present in the database.

    Example return value:
        ["Operating", "Investing", "Financing"]
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT category FROM cash_flows ORDER BY category;")
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def get_cash_flow_amount(year: Union[int, str], category: str) -> float:
    """Return the cash-flow amount (in millions of USD) for *year*/*category*.

    The *category* argument is case-insensitive.  If no record exists for the
    provided combination, the function raises a *KeyError* so that an agent
    must handle missing or misspelled categories explicitly.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount FROM cash_flows
            WHERE year = ? AND LOWER(category) = LOWER(?)
            """,
            (int(year), category),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"No cash-flow record for year={year}, category='{category}'.")
        return float(row[0])
    finally:
        conn.close()


__all__ = [
    "list_cash_flow_categories",
    "get_cash_flow_amount",
]