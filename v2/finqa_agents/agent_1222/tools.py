import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

DB_FILE = "synthetic_finance.db"  # default name used by the DB generator

# --------------------------- Helper Layer --------------------------- #

def _get_connection(db_path: str = DB_FILE):
    """Return a read-only connection to the SQLite database."""
    # uri with readonly flag prevents accidental writes
    uri_path = Path(db_path).resolve().as_uri()
    return sqlite3.connect(f"file:{uri_path}?mode=ro", uri=True)


# ------------------------------ TOOLS ------------------------------ #

def list_acquisitions_in_year(year: int) -> List[Dict]:
    """Return a list with basic information for all acquisitions in a given fiscal year.

    Each element in the returned list is a dictionary containing:
        id               – primary key of the acquisition row
        purchase_date    – ISO date string (YYYY-MM-DD)
        description      – text description of the acquisition
    """
    query = """
        SELECT id, purchase_date, description
        FROM acquisitions
        WHERE substr(purchase_date, 1, 4) = ?
        ORDER BY purchase_date;
    """
    with _get_connection() as con:
        cur = con.execute(query, (str(year),))
        rows = cur.fetchall()

    result: List[Dict] = [
        {"id": r[0], "purchase_date": r[1], "description": r[2]} for r in rows
    ]
    return result


def get_total_price_million(acquisition_id: int) -> float:
    """Return the total purchase price (in millions of dollars) for a given acquisition."""
    query = "SELECT total_price_million FROM acquisitions WHERE id = ?;"
    with _get_connection() as con:
        cur = con.execute(query, (acquisition_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No acquisition found with id {acquisition_id}")
    return float(row[0])


def get_in_service_allocation_million(acquisition_id: int) -> float:
    """Return the amount (in millions of dollars) allocated to in-service real estate assets for a given acquisition."""
    query = "SELECT in_service_alloc_million FROM acquisitions WHERE id = ?;"
    with _get_connection() as con:
        cur = con.execute(query, (acquisition_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No acquisition found with id {acquisition_id}")
    return float(row[0])