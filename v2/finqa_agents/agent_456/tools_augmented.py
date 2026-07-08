"""tools_augmented.py
A richer collection of tools built on top of the *augmented* synthetic_finance.db
schema.  No raw SQL is ever exposed to the user; instead, every interaction is
wrapped in a single-purpose function whose docstring explains the intended use-
case.  Most of the higher-level analytical tasks will require chaining several
of these tools (multi-hop reasoning).
"""

from typing import List, Tuple, Union
import sqlite3

# --------------------------------------------------------------------------- #
# Internal helpers                                                             #
# --------------------------------------------------------------------------- #

DB_PATH: str = "synthetic_finance.db"

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run *query* and return all rows as a list of tuples."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetch_one(query: str, params: Tuple = ()) -> Union[int, float, str, None]:
    """Run *query* expected to yield a single scalar cell and return it."""
    rows = _fetch_all(query, params)
    if not rows:
        return None
    return rows[0][0]

# --------------------------------------------------------------------------- #
# Reference-data tools                                                         #
# --------------------------------------------------------------------------- #

def list_regions() -> List[str]:
    """Return every region name present in the reference table (order arbitrary)."""
    rows = _fetch_all("SELECT name FROM region ORDER BY name;")
    return [r[0] for r in rows]


def list_business_lines() -> List[str]:
    """Return the set of business-line identifiers (e.g. ‘residential’)."""
    rows = _fetch_all("SELECT name FROM business_line ORDER BY name;")
    return [r[0] for r in rows]


def list_fiscal_years() -> List[int]:
    """Return every fiscal year stored in the DB (ascending)."""
    rows = _fetch_all("SELECT year FROM fiscal_year ORDER BY year;")
    return [int(r[0]) for r in rows]

# --------------------------------------------------------------------------- #
# Fact-table accessors                                                         #
# --------------------------------------------------------------------------- #

def get_vehicle_count_by_region_and_year(business_line: str, region: str, year: int) -> int:
    """Retrieve vehicle count for a specific (business_line, region, year) triple.

    Example
    -------
    >>> get_vehicle_count_by_region_and_year("residential", "North", 2017)
    2016
    """
    query = (
        """
        SELECT fs.vehicle_count
        FROM fleet_stats fs
        JOIN business_line bl ON bl.id = fs.business_id
        JOIN region        r  ON r.id  = fs.region_id
        JOIN fiscal_year   fy ON fy.id = fs.year_id
        WHERE bl.name = ? AND r.name = ? AND fy.year = ?;
        """
    )
    result = _fetch_one(query, (business_line.lower(), region, year))
    if result is None:
        raise ValueError("No data for the specified (business_line, region, year) combination.")
    return int(result)


def sum_vehicle_counts_across_regions(business_line: str, year: int) -> int:
    """Return the total vehicle count for *business_line* in *year* aggregated
    over all regions.  Internally performs a SQL SUM but one may choose to
    replicate the aggregation manually by first calling `list_regions()` and
    then `get_vehicle_count_by_region_and_year` in a loop (two-hop path).
    """
    query = (
        """
        SELECT SUM(fs.vehicle_count)
        FROM fleet_stats fs
        JOIN business_line bl ON bl.id = fs.business_id
        JOIN fiscal_year   fy ON fy.id = fs.year_id
        WHERE bl.name = ? AND fy.year = ?;
        """
    )
    result = _fetch_one(query, (business_line.lower(), year))
    if result is None:
        raise ValueError("No aggregated data for the specified business_line and year.")
    return int(result)


# --------------------------------------------------------------------------- #
# Numeric utilities                                                            #
# --------------------------------------------------------------------------- #

def compute_ratio(numerator: int, denominator: int, ndigits: int = 2) -> float:
    """Return rounded *numerator / denominator* with *ndigits* decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must not be zero.")
    return round(numerator / denominator, ndigits)


# --------------------------------------------------------------------------- #
# Supplementary (potentially distracting) tools                                #
# --------------------------------------------------------------------------- #

def get_average_vehicle_age(business_line: str, year: int) -> float:
    """Return the *mean* age for the given line/year (not needed for the task)."""
    query = (
        """
        SELECT AVG(fs.avg_age)
        FROM fleet_stats fs
        JOIN business_line bl ON bl.id = fs.business_id
        JOIN fiscal_year   fy ON fy.id = fs.year_id
        WHERE bl.name = ? AND fy.year = ?;
        """
    )
    result = _fetch_one(query, (business_line.lower(), year))
    if result is None:
        raise ValueError("Missing average-age data.")
    return float(result)


def get_most_recent_year() -> int:
    """Return the latest fiscal year recorded in the DB (could be misleading)."""
    query = "SELECT MAX(year) FROM fiscal_year;"
    result = _fetch_one(query)
    return int(result) if result is not None else None
