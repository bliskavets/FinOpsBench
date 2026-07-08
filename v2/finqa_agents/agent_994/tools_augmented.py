import sqlite3
from functools import lru_cache
from typing import List, Tuple

"""
A richer toolset that operates on the augmented synthetic
database produced by ``synthetic_db_generator_augmented.py``.

The functions are intentionally granular so that solving the
Teleflex-ROI task requires several hops:
    1. Resolve the company name -> internal id.
    2. Fetch the indexed performance figures for the years of
       purchase and sale using the id.
    3. Perform the mathematical ROI calculation.

Several additional helper tools are exposed that are *not* required
for the gold plan but could tempt an uninformed agent into longer
paths, adding difficulty to the environment.
"""

DB_PATH = "synthetic_finance.db"


@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a cached *read-only* connection to the SQLite database."""
    # URI flag mode=ro => read-only; immutable=1 would also work but
    # is less portable across SQLite builds.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Core tools required for the reference solution
# ---------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """Return the internal id of a company given its name (case-insensitive)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id FROM company
        WHERE LOWER(name) = LOWER(?)
        """,
        (company_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return int(row[0])


def get_index_id(index_name: str) -> int:
    """Return the internal id of a market index given its name."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id FROM market_index
        WHERE LOWER(name) = LOWER(?)
        """,
        (index_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Market index '{index_name}' not found.")
    return int(row[0])


def get_yearly_value_for_company(company_id: int, year: int) -> float:
    """Retrieve the $100-indexed value for a *company* in a given year."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT index_value
        FROM yearly_performance
        WHERE entity_type = 'company' AND entity_id = ? AND year = ?
        """,
        (company_id, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No performance data for company id={company_id} year={year}.")
    return float(row[0])


def get_yearly_value_for_index(index_id: int, year: int) -> float:
    """Retrieve the $100-indexed value for a *market index* in a given year."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT index_value
        FROM yearly_performance
        WHERE entity_type = 'index' AND entity_id = ? AND year = ?
        """,
        (index_id, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No performance data for index id={index_id} year={year}.")
    return float(row[0])


def calculate_roi(initial_value: float, final_value: float) -> float:
    """Calculate ROI percentage given initial and final value."""
    if initial_value == 0:
        raise ZeroDivisionError("Initial value cannot be zero when calculating ROI.")
    return (final_value - initial_value) / initial_value * 100


# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not needed for the optimal chain)
# ---------------------------------------------------------------------------

def list_companies_by_sector(sector: str) -> List[str]:
    """Return a list of company names that belong to the supplied sector."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT name FROM company
        WHERE LOWER(sector) = LOWER(?)
        ORDER BY name
        """,
        (sector,),
    )
    return [row[0] for row in cur.fetchall()]


def get_company_profile(company_id: int) -> Tuple[str, str, str]:
    """Return (name, sector, country) for the given company id."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name, sector, country FROM company WHERE id = ?", (company_id,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company with id={company_id} not found.")
    return row  # type: ignore


def average_index_value_over_period(entity_type: str, entity_id: int, start_year: int, end_year: int) -> float:
    """Return the arithmetic mean of index values over a period for a company or index."""
    if entity_type not in {"company", "index"}:
        raise ValueError("entity_type must be either 'company' or 'index'")
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(index_value)
        FROM yearly_performance
        WHERE entity_type = ? AND entity_id = ? AND year BETWEEN ? AND ?
        """,
        (entity_type, entity_id, start_year, end_year),
    )
    row = cur.fetchone()
    if row is None or row[0] is None:
        raise ValueError("No data for the specified parameters.")
    return float(row[0])
