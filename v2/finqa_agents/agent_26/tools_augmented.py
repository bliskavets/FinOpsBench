import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import List, Tuple, Dict

"""
Augmented tools for accessing the synthetic_finance.db built by
`synthetic_db_generator_augmented.py`.

All helpers purposefully expose *just enough* information for an agent to
resolve the task, while also providing additional distracting utilities that
are **not** necessary for the final answer.
"""

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# INTERNAL HELPERS (not exposed as tools)
# ---------------------------------------------------------------------------

def _query_one(query: str, params: Tuple = ()):
    """Run a SELECT that is expected to return exactly one scalar value."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for query")
        return row[0]


def _query_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# PUBLIC TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------

def list_asset_types() -> List[str]:
    """Return a list of all available asset-type codes (e.g. 'conduit_assets')."""
    rows = _query_all("SELECT code FROM asset_types ORDER BY code")
    return [r[0] for r in rows]


def describe_asset_type(code: str) -> str:
    """Return the human-readable description for a given asset-type code."""
    return _query_one("SELECT description FROM asset_types WHERE code = ?", (code,))


def list_available_years() -> List[int]:
    """Return all calendar years for which _any_ asset data exists (sorted)."""
    rows = _query_all("SELECT year FROM years ORDER BY year")
    return [r[0] for r in rows]


def list_regions() -> List[str]:
    """Return distinct geographical regions contained in the database."""
    rows = _query_all("SELECT DISTINCT region FROM countries ORDER BY region")
    return [r[0] for r in rows]


def get_asset_amount(country: str, year: int, asset_type_code: str) -> float:
    """Return the amount (in billions USD) for a single (country, year, asset-type)."""
    query = (
        """
        SELECT a.amount_bil
        FROM assets a
        JOIN countries c  ON c.id  = a.country_id
        JOIN years     y  ON y.id  = a.year_id
        JOIN asset_types t ON t.id = a.asset_type
        WHERE c.name = ? AND y.year = ? AND t.code = ?
        """
    )
    return _query_one(query, (country.lower(), year, asset_type_code))


def get_total_assets_by_year_and_type(year: int, asset_type_code: str) -> float:
    """Return the *total* amount (sum across all countries) for a given year & asset-type."""
    query = (
        """
        SELECT SUM(a.amount_bil)
        FROM assets a
        JOIN years y       ON y.id = a.year_id
        JOIN asset_types t ON t.id = a.asset_type
        WHERE y.year = ? AND t.code = ?
        """
    )
    return _query_one(query, (year, asset_type_code))


def get_total_assets_by_year_type_region(year: int, asset_type_code: str, region: str) -> float:
    """Total amount for a given asset-type *within* a geographical region (noise helper)."""
    query = (
        """
        SELECT SUM(a.amount_bil)
        FROM assets a
        JOIN countries c   ON c.id = a.country_id
        JOIN years y       ON y.id = a.year_id
        JOIN asset_types t ON t.id = a.asset_type
        WHERE y.year = ? AND t.code = ? AND c.region = ?
        """
    )
    return _query_one(query, (year, asset_type_code, region))


def top_countries_by_asset(year: int, asset_type_code: str, top_n: int = 5) -> List[Tuple[str, float]]:
    """Return the *top N* countries holding the highest amount for a given year & asset type.
    This is **not** required for the target task, but may distract an agent.
    """
    query = (
        """
        SELECT c.name, a.amount_bil
        FROM assets a
        JOIN countries c   ON c.id = a.country_id
        JOIN years y       ON y.id = a.year_id
        JOIN asset_types t ON t.id = a.asset_type
        WHERE y.year = ? AND t.code = ?
        ORDER BY a.amount_bil DESC
        LIMIT ?
        """
    )
    return _query_all(query, (year, asset_type_code, top_n))


def calculate_percentage_change(new_value: float, old_value: float) -> str:
    """Compute percentage change (old -> new) formatted with one decimal place and '%' sign."""
    new_d, old_d = Decimal(str(new_value)), Decimal(str(old_value))
    pct = (new_d - old_d) / old_d * Decimal(100)
    pct = pct.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{pct}%"