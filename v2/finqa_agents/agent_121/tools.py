import sqlite3
from typing import List, Dict, Any, Optional

DB_PATH = "synthetic_finance.db"  # default location; tests may override by monkey-patching


def _connect(db_path: str = DB_PATH):
    """Internal helper to create a read-only connection to the SQLite DB."""
    # SQLite does not have explicit read-only flag before 3.8.0, but we can use URI mode
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Dividend related helpers
# ---------------------------------------------------------------------------

def list_dividend_declarations(company_name: str, year: int) -> List[Dict[str, Any]]:
    """
    Return basic information about all dividend declarations for a given company in a specific year.

    Each element of the returned list is a dict with the following keys:
      id               – internal identifier of the dividend record (int)
      declaration_date – ISO date string (YYYY-MM-DD)

    Example
    -------
    >>> list_dividend_declarations("ExampleCo", 2019)
    [{'id': 1, 'declaration_date': '2019-02-13'}]
    """
    query = (
        """
        SELECT d.id, d.declaration_date
        FROM dividends d
        JOIN companies c ON c.id = d.company_id
        WHERE c.name = ? AND substr(d.declaration_date, 1, 4) = ?
        ORDER BY d.declaration_date
        """
    )
    with _connect() as conn:
        rows = conn.execute(query, (company_name, str(year))).fetchall()
    return [{"id": row[0], "declaration_date": row[1]} for row in rows]


def get_dividend_per_share(dividend_id: int) -> Optional[float]:
    """
    Given a dividend record id, return the dividend amount declared per share in USD.
    Returns None if the id does not exist.
    """
    query = "SELECT dividend_per_share FROM dividends WHERE id = ?"
    with _connect() as conn:
        row = conn.execute(query, (dividend_id,)).fetchone()
    return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# Shareholder statistics helpers
# ---------------------------------------------------------------------------

def get_registered_holder_count(company_name: str, snapshot_date: str) -> Optional[int]:
    """
    Return the number of registered holders for a company on (or closest prior to) a given date.

    The function first attempts to find an exact snapshot. If none exists, it will return the
    most recent snapshot prior to the specified date. Returns None if no snapshot is available.

    Parameters
    ----------
    company_name : str
        The company to query for.
    snapshot_date : str
        ISO date (YYYY-MM-DD) that serves as the reference point.
    """
    with _connect() as conn:
        # company id lookup
        c_row = conn.execute("SELECT id FROM companies WHERE name = ?", (company_name,)).fetchone()
        if c_row is None:
            return None
        company_id = c_row[0]

        # Exact match first
        row = conn.execute(
            """
            SELECT registered_holders, snapshot_date
            FROM shareholder_stats
            WHERE company_id = ? AND snapshot_date <= ?
            ORDER BY snapshot_date DESC
            LIMIT 1
            """,
            (company_id, snapshot_date),
        ).fetchone()

    return None if row is None else int(row[0])
