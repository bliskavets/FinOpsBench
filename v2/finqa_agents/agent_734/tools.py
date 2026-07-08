import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_conn():
    """Internal helper to create a read-only connection to the SQLite DB."""
    # Using uri with immutable=1 makes the database read-only which is safer for tools.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


# ========== PUBLIC TOOLS ========== #

def list_eurosport_brands() -> List[str]:
    """Return a list of all Eurosport brand names available in the database.

    Example:
        >>> list_eurosport_brands()
        ['eurosport', 'eurosport 2', 'eurosportnews']
    """
    query = "SELECT brand FROM network_viewing_subscribers WHERE brand LIKE 'eurosport%' ORDER BY brand;"
    with _get_conn() as conn:
        cur = conn.execute(query)
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_viewing_subscribers_by_brand(brand_name: str) -> Union[int, None]:
    """Return the number of viewing subscribers (in millions) for the requested Eurosport brand.

    Args:
        brand_name: Exact brand name to look up (case-insensitive).

    Returns:
        Integer value representing subscribers in millions. If the brand does not exist, None is returned.
    """
    query = """
        SELECT subscribers_million
        FROM network_viewing_subscribers
        WHERE LOWER(brand) = LOWER(?)
        LIMIT 1;
    """
    with _get_conn() as conn:
        cur = conn.execute(query, (brand_name,))
        row = cur.fetchone()
    return row[0] if row else None


__all__ = [
    "list_eurosport_brands",
    "get_viewing_subscribers_by_brand",
]