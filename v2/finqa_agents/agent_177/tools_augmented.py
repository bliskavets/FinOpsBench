import os
import sqlite3
from typing import List, Tuple, Dict, Any

"""tools_augmented.py

An augmented toolset that enables an LLM agent to navigate a richer
macroeconomic-rates database produced by `synthetic_db_generator_augmented.py`.
The benchmark task can still be solved, but now requires multiple tool calls
(e.g. resolve country → resolve rate type → fetch rate → compute difference).
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Allow overriding the DB location so the same tools work in different CI jobs.
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helpers (internal use only — not exposed as tools)
# ---------------------------------------------------------------------------

def _with_connection(fn):
    """Decorator to open / close a SQLite connection transparently."""

    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            result = fn(conn, *args, **kwargs)
            return result
        finally:
            conn.close()

    return wrapper

# ---------------------------------------------------------------------------
# Core TOOLS (intended for agent consumption)
# ---------------------------------------------------------------------------

@_with_connection
def lookup_country_code(conn: sqlite3.Connection, country_name: str) -> str:
    """Return the ISO-like country code for a given human country name.

    Example: "United States" → "US"
    Raises ValueError if the country is not present.
    """
    cur = conn.execute(
        "SELECT code FROM countries WHERE lower(name) = lower(?) LIMIT 1",
        (country_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Country '{country_name}' not found in database.")
    return str(row[0])


@_with_connection
def lookup_rate_type_id(conn: sqlite3.Connection, rate_type_name: str) -> int:
    """Return the integer `rate_types.id` for a supplied rate type name.

    Example: "Federal Funds" → 1 (depending on population order).
    Raises ValueError if the rate type is not present.
    """
    cur = conn.execute(
        "SELECT id FROM rate_types WHERE lower(name) = lower(?) LIMIT 1",
        (rate_type_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Rate type '{rate_type_name}' not found in database.")
    return int(row[0])


@_with_connection
def fetch_average_rate(
    conn: sqlite3.Connection,
    country_code: str,
    year: int,
    rate_type_id: int,
) -> float:
    """Fetch the average interest rate for (country, year, rate_type).

    Parameters
    ----------
    country_code : str
        ISO-like code as returned by `lookup_country_code` (e.g. "US").
    year : int
        Calendar year, e.g. 2009.
    rate_type_id : int
        Primary-key ID for the desired rate type, e.g. as returned by
        `lookup_rate_type_id`.

    Returns
    -------
    float
        Average rate expressed in percent (e.g. 1.94 for 1.94%).
    """
    cur = conn.execute(
        """
        SELECT avg_rate_percent
        FROM macro_rates
        WHERE country_code = ? AND year = ? AND rate_type_id = ?
        LIMIT 1
        """,
        (country_code, year, rate_type_id),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No rate found for {country_code} in {year} with rate_type_id={rate_type_id}."
        )
    return float(row[0])


def calculate_rate_difference(later_year_rate: float, earlier_year_rate: float) -> float:
    """Compute the change in percentage points between two rates.

    The formula is `later_year_rate - earlier_year_rate`.  A negative result
    therefore signifies a decline from the earlier year to the later year.
    """
    return later_year_rate - earlier_year_rate

# ---------------------------------------------------------------------------
# Auxiliary / Distractor tools (may tempt an uninformed agent)
# ---------------------------------------------------------------------------

@_with_connection
def list_countries(conn: sqlite3.Connection) -> List[str]:
    """Return a list of all country names available in the database."""
    return [row[0] for row in conn.execute("SELECT name FROM countries ORDER BY name")]


@_with_connection
def list_rate_types(conn: sqlite3.Connection) -> List[str]:
    """Return a list of all rate type names available in the database."""
    return [row[0] for row in conn.execute("SELECT name FROM rate_types ORDER BY name")]


@_with_connection
def fetch_all_rates_for_country_year(
    conn: sqlite3.Connection, country_code: str, year: int
) -> List[Tuple[str, float]]:
    """Return (rate_type_name, avg_rate) for every rate type for the given year.

    Useful, but also a potential distraction as it returns more data than
    is strictly necessary for the benchmark task.
    """
    cur = conn.execute(
        """
        SELECT rt.name, mr.avg_rate_percent
        FROM macro_rates AS mr
        JOIN rate_types AS rt ON rt.id = mr.rate_type_id
        WHERE mr.country_code = ? AND mr.year = ?
        ORDER BY rt.name
        """,
        (country_code, year),
    )
    return [(row[0], float(row[1])) for row in cur.fetchall()]