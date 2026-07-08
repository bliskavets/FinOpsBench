import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    """Execute *query* and return the first column of the first row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s" % query)
    return row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Constants that reflect our *primary* disclosure channels.
# These are used so that the agent can explicitly focus on the numbers that
# appear in the company disclosure (Americas, Europe, Asia-Pacific limited to
# Australia & New Zealand).
# ---------------------------------------------------------------------------

_DISTRACTOR_COUNTRIES = {
    "South Africa",
    "China",
    "Japan",
    "Russia",
}

# We purposefully expose the distractor list through a helper so that an agent
# could, in theory, discover it and avoid those rows.

def list_distractor_countries() -> List[str]:
    """Return country names that are *not* part of the company’s primary
    wholesale disclosure. Using these in aggregations will lead to an incorrect
    answer. This tool is provided to increase optional reasoning paths and as
    a potential *red herring*."""
    return sorted(_DISTRACTOR_COUNTRIES)

# ---------------------------------------------------------------------------
# Public tools that the agent can invoke
# ---------------------------------------------------------------------------

def list_countries_by_continent(continent_keyword: str, primary_only: bool = True) -> List[str]:
    """
    Return all country names whose *continent* matches *continent_keyword* (case
    insensitive).

    If *primary_only* is True (default), countries known to be outside of the
    company’s primary wholesale disclosure (the distractor list) are filtered
    out.  Setting *primary_only* to False yields every match and can therefore
    include traps.
    """
    continent_keyword = continent_keyword.lower()
    rows = _fetch_all(
        "SELECT country FROM geography WHERE lower(continent) LIKE '%' || ? || '%'",
        (continent_keyword,),
    )
    countries = [r[0] for r in rows]

    if primary_only:
        countries = [c for c in countries if c not in _DISTRACTOR_COUNTRIES]
    return sorted(countries)


def get_doors_for_country(as_of_date: str, country_name: str) -> int:
    """Return the number of *doors* for *country_name* as of *as_of_date*."""
    query = (
        "SELECT value FROM wholesale_metrics m "
        "JOIN geography g ON g.geography_id = m.geography_id "
        "WHERE m.metric = 'doors' AND m.as_of = ? AND g.country = ?"
    )
    return int(_fetch_one(query, (as_of_date, country_name)))


def get_metric_for_country(as_of_date: str, country_name: str, metric: str) -> int:
    """General-purpose accessor returning *metric* for *country_name* on a given date."""
    query = (
        "SELECT value FROM wholesale_metrics m "
        "JOIN geography g ON g.geography_id = m.geography_id "
        "WHERE m.metric = ? AND m.as_of = ? AND g.country = ?"
    )
    return int(_fetch_one(query, (metric, as_of_date, country_name)))


def get_total_worldwide_doors(as_of_date: str, primary_only: bool = True) -> int:
    """
    Return the *total* number of doors worldwide for the supplied date.

    If *primary_only* is True (default) countries in the distractor list are
    excluded from the aggregation, mirroring the numbers cited in the annual
    report. With *primary_only=False* every country in the DB is included.
    """
    if primary_only:
        placeholders = ",".join(["?"] * len(_DISTRACTOR_COUNTRIES))
        query = (
            f"SELECT SUM(value) FROM wholesale_metrics m "
            f"JOIN geography g ON g.geography_id = m.geography_id "
            f"WHERE m.metric = 'doors' AND m.as_of = ? AND g.country NOT IN ({placeholders})"
        )
        params = (as_of_date, *sorted(_DISTRACTOR_COUNTRIES))
        return int(_fetch_one(query, params))
    else:
        query = (
            "SELECT SUM(value) FROM wholesale_metrics "
            "WHERE metric = 'doors' AND as_of = ?"
        )
        return int(_fetch_one(query, (as_of_date,)))


def list_available_metrics() -> List[str]:
    """Return the distinct set of metric names stored in the wholesale_metrics table."""
    rows = _fetch_all("SELECT DISTINCT metric FROM wholesale_metrics", ())
    return sorted(r[0] for r in rows)
