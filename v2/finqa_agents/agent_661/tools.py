import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _query_db(query: str, params: Tuple = ()) -> List[sqlite3.Row]:
    """Internal helper to run a read-only query against the SQLite database.
    Returns a list of sqlite3.Row so callers can access columns by name.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def list_lifo_years_for_company(company_type: str) -> List[int]:
    """Return a sorted list of fiscal years for which there is a LIFO provision
    entry recorded for the given company type (e.g. "successor" or
    "predecessor").
    """
    rows = _query_db(
        """
        SELECT DISTINCT fiscal_year FROM lifo_provisions
        WHERE company_type = ?
        ORDER BY fiscal_year
        """,
        (company_type.lower(),),
    )
    return [row["fiscal_year"] for row in rows]


def get_lifo_provision(company_type: str, fiscal_year: int) -> float:
    """Retrieve the LIFO provision amount (in millions) for the specified
    company type and fiscal year. Raises ValueError if no matching record is
    found.
    """
    rows = _query_db(
        """
        SELECT amount_million FROM lifo_provisions
        WHERE company_type = ? AND fiscal_year = ?
        LIMIT 1
        """,
        (company_type.lower(), fiscal_year),
    )
    if not rows:
        raise ValueError(
            f"No LIFO provision found for company_type='{company_type}' year={fiscal_year}"
        )
    return float(rows[0]["amount_million"])
