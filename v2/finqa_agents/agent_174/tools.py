import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

def _open_connection():
    """Open a read-only connection to the SQLite DB."""
    # SQLite URI for read-only mode (prevents agents from mutating the DB)
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def get_obligation_amount(category: str) -> float:
    """
   Retrieve the dollar amount (in millions) for a given contractual-obligation
    category.  Example categories include:
        • "purchase_obligations"
        • "long_term_debt"
        • "operating_leases"

    Returns
    -------
    float
        Dollar amount (millions) for the requested category.  Raises a
        ValueError if the category does not exist.
    """
    conn = _open_connection()
    try:
        cur = conn.execute(
            "SELECT amount_mm FROM obligations WHERE category = ?", (category,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown obligation category: {category}")
        return row[0]
    finally:
        conn.close()


def get_total_aggregate_obligations() -> float:
    """
   Return the total aggregate contractual obligations (in millions of dollars)
    as reported in the summary table.
    """
    conn = _open_connection()
    try:
        cur = conn.execute("SELECT total_mm FROM obligations_summary WHERE id = 1")
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Total obligations not found in database.")
        return row[0]
    finally:
        conn.close()