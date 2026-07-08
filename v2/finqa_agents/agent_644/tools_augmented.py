import sqlite3
from pathlib import Path
from typing import List

# Default location of the synthetic DB that `synthetic_db_generator_augmented.py` creates
_DB_PATH = Path("synthetic_finance.db")

############################################################
# Internal helpers (not meant to be used by the LLM agent) #
############################################################

def _run_single_value(query: str, params: tuple):
    """Run a SELECT that is expected to return exactly one row & one column."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError("Query returned no rows – check your parameters: %s" % str(params))
    return row[0]


def _run_column(query: str, params: tuple) -> List:
    """Return the first column from *all* rows of a query as a Python list."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

########################
# Public-facing tools. #
########################

# NOTE: Each public function below is a *tool* that the agent may invoke via
# the ToolCalling interface.  Keep signatures JSON-serialisable (primitive
# types or lists of primitives).


def get_country_ids_by_type(domestic_type: str) -> List[int]:
    """
    Retrieve a list of country IDs that belong to a particular category:
    "domestic" – the company’s home country (United States) – or
    "international" – every other country.

    Args:
        domestic_type (str): Either "domestic" or "international" (case-insensitive).

    Returns:
        List[int]: Sorted list of integer IDs for matching countries.
    """
    if domestic_type.lower() not in {"domestic", "international"}:
        raise ValueError("domestic_type must be either 'domestic' or 'international'")

    flag_val = 1 if domestic_type.lower() == "domestic" else 0

    query = """
        SELECT id
        FROM countries
        WHERE is_domestic = ?
        ORDER BY id ASC;
    """
    return _run_column(query, (flag_val,))


def sites_built_for_country(year: int, country_id: int) -> int:
    """
    Return the number of new communications sites acquired/constructed for a
    single country during a given year.

    Args:
        year (int): Calendar year (e.g., 2010)
        country_id (int): The numeric ID of the country (see countries table)

    Returns:
        int: Number of sites for that (year, country) pair.  Zero is returned
             if the row does not exist – this avoids raising exceptions when
             querying distractor countries.
    """
    query = """
        SELECT COALESCE(
            (SELECT sites_built
             FROM site_acquisitions
             WHERE year = ? AND country_id = ?),
            0
        );
    """
    return int(_run_single_value(query, (year, country_id)))


def total_sites_for_countries(year: int, country_ids: List[int]) -> int:
    """
    Aggregate the total number of sites across several countries for a single
    year.  Supply the list that `get_country_ids_by_type` returns to obtain the
    domestic or international figure.

    Args:
        year (int): Year of interest (e.g., 2010)
        country_ids (List[int]): List of country IDs to include in the sum.

    Returns:
        int: Sum of sites_built for the specified countries & year.  Countries
             with no entry for the given year contribute zero.
    """
    if not country_ids:  # Empty list ⇒ sum is zero
        return 0

    # Build a variable-length placeholder list for the SQL IN (…) clause, e.g. (?,?,?)
    in_clause = ",".join(["?"] * len(country_ids))
    query = f"""
        SELECT COALESCE(SUM(sites_built), 0)
        FROM site_acquisitions
        WHERE year = ? AND country_id IN ({in_clause});
    """
    params = (year, *country_ids)
    return int(_run_single_value(query, params))

###########################
# Distraction / side tools
###########################

# The tools below are *not* needed for the optimal solution path, but they are
# exposed to increase the action space and make the environment more
# challenging.


def list_regions() -> List[str]:
    """Return the names of all geographic regions present in the DB."""
    query = "SELECT name FROM regions ORDER BY name ASC;"
    return _run_column(query, tuple())


def get_countries_in_region(region_name: str) -> List[str]:
    """Return country names belonging to a particular region."""
    query = """
        SELECT c.name
        FROM countries AS c
        JOIN regions AS r ON r.id = c.region_id
        WHERE LOWER(r.name) = LOWER(?)
        ORDER BY c.name ASC;
    """
    return _run_column(query, (region_name,))


def is_country_domestic(country_name: str) -> bool:
    """Check whether a given country is considered the company’s domestic market."""
    query = "SELECT is_domestic FROM countries WHERE LOWER(name) = LOWER(?);"
    return bool(_run_single_value(query, (country_name,)))
