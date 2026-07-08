import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default location created by the synthetic_db_generator


def _fetch_single_value(year: int, category: str, region: str = "total") -> Optional[float]:
    """Internal helper to fetch a single mmboe value from the database.

    Returns None if the row is not found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM pud_changes
        WHERE year = ? AND category = ? AND region = ?
        """,
        (year, category, region),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_extensions_and_discoveries_total(year: int) -> float:
    """Return the total extensions & discoveries volume (in mmboe) for a given year."""
    value = _fetch_single_value(year, "extensions_and_discoveries")
    if value is None:
        raise ValueError(f"Extensions & discoveries data for year {year} not found in DB.")
    return value


def get_proved_undeveloped_reserves_total(year: int) -> float:
    """Return the total proved undeveloped reserves (in mmboe) for the end of the given year."""
    value = _fetch_single_value(year, "proved_undeveloped_reserves")
    if value is None:
        raise ValueError(f"PUD reserves data for year {year} not found in DB.")
    return value
