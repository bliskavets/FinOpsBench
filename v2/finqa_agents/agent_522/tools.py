import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – internal (NOT exposed as a tool) to open a connection in readonly
# mode so that tools cannot mutate the database.
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the finance SQLite database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH}. Have you run synthetic_db_generator.py ?"
        )
    # URI mode with immutable=1 opens the DB read-only (SQLite ≥3.22).
    uri = f"file:{DB_PATH.as_posix()}?immutable=1"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# TOOLS
# ---------------------------------------------------------------------------

def get_total_consumer_packaging_sales(year: int) -> float:
    """
    Return total consumer-packaging *sales* for the requested year.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g. 2011).

    Returns
    -------
    float
        Sales figure expressed in *millions* of US dollars.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT sales FROM total_consumer_sales WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No total consumer-packaging sales found for year {year}.")
        return float(row[0])


def get_regional_consumer_packaging_sales(region: str, year: int) -> float:
    """
    Return consumer-packaging *net sales* for a particular region and year.

    Parameters
    ----------
    region : str
        Name of the sales region (e.g. "North America"). Case-insensitive.
    year : int
        Calendar year of interest (e.g. 2011).

    Returns
    -------
    float
        Net-sales figure expressed in *millions* of US dollars.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT sales FROM regional_consumer_sales
            WHERE year = ? AND lower(region) = lower(?);
            """,
            (year, region),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No regional consumer-packaging sales for region '{region}' in {year}."
            )
        return float(row[0])


def list_consumer_packaging_regions(year: int = None) -> List[str]:
    """
    List all regions for which consumer-packaging sales data is available.

    If *year* is provided, restrict the listing to that particular year; else
    aggregate across all years present in the database.
    """
    query = "SELECT DISTINCT region FROM regional_consumer_sales"
    params: tuple = ()
    if year is not None:
        query += " WHERE year = ?"
        params = (year,)

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return [r[0] for r in cur.fetchall()]
