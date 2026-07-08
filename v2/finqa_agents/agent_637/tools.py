import sqlite3
from pathlib import Path
from typing import List, Union

DB_FILE = "synthetic_finance.db"  # default location created by the DB generator

# ---------------------------------------------------------------------------
# Tool helpers
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a *new* SQLite connection to the synthetic finance DB.

    The file is expected to live in the current working directory (the same
    place where the DB generator writes it). A fresh connection is returned on
    every call so that individual tool invocations stay independent.
    """
    db_path = Path(DB_FILE)
    if not db_path.exists():
        raise FileNotFoundError(
            f"The SQLite database file '{DB_FILE}' does not exist. "
            "Have you run synthetic_db_generator.py?"
        )
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    return con

# ---------------------------------------------------------------------------
# Tools available to the agent
# ---------------------------------------------------------------------------

def list_factory_store_regions(as_of_date: str = "2014-03-29") -> List[str]:
    """Return a list of region names that have factory-store counts recorded for
    *as_of_date*.

    Example:
        >>> list_factory_store_regions("2014-03-29")
        ["the americas", "europe", "asia (a)", "total"]
    """
    with _get_connection() as con:
        cur = con.execute(
            "SELECT region FROM factory_stores WHERE as_of_date = ? ORDER BY id;",
            (as_of_date,),
        )
        return [row["region"] for row in cur.fetchall()]


def get_factory_store_count(region: str, as_of_date: str = "2014-03-29") -> int:
    """Return the number of factory stores for a *region* as of *as_of_date*.

    The *region* comparison is case-insensitive and allows partial matching. For
    instance, passing "Americas" will correctly match the row "the americas".
    """
    region_clause = f"%{region.strip().lower()}%"
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT store_count
            FROM factory_stores
            WHERE lower(region) LIKE ? AND as_of_date = ?
            """,
            (region_clause, as_of_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No store-count entry found for region like '{region}' on {as_of_date}."
            )
        return int(row["store_count"])


def get_total_factory_stores(as_of_date: str = "2014-03-29") -> int:
    """Return the *total* number of factory stores recorded for *as_of_date*."""
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT store_count
              FROM factory_stores
             WHERE lower(region) = 'total' AND as_of_date = ?
            """,
            (as_of_date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No total row found for date {as_of_date}.")
        return int(row["store_count"])


def calculate_percentage(part: Union[int, float], total: Union[int, float]) -> str:
    """Return the percentage that *part* represents of *total* as an integer
    percentage string, e.g. "64%".
    """
    if total == 0:
        raise ValueError("'total' cannot be zero when calculating a percentage.")
    pct = round(part / total * 100)
    return f"{pct}%"
