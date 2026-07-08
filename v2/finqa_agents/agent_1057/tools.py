import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helper (not exposed as a tool).
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    """Internal helper that executes *query* with *params* and returns the first
    column of the first row. It raises ValueError if no row is found. This
    helper keeps the public tools concise and enforces a single connection
    policy.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s" % query)
    return row[0]

# ---------------------------------------------------------------------------
# Public tools available to the agent.
# ---------------------------------------------------------------------------

def get_doors_for_geography(as_of_date: str, geography_keyword: str) -> int:
    """
    Return the number of wholesale *doors* for the geography that *contains*
    the given *geography_keyword* (case-insensitive) as of *as_of_date*.

    Example usage:
        get_doors_for_geography("2016-04-02", "europe")  -> 5625

    This abstraction prevents the agent from issuing raw SQL while still
    allowing flexible matching on the geography name.
    """
    query = (
        "SELECT doors FROM wholesale_doors "
        "WHERE as_of = ? AND lower(geography) LIKE '%' || lower(?) || '%'"
    )
    return int(_fetch_one(query, (as_of_date, geography_keyword)))


def get_total_wholesale_doors(as_of_date: str) -> int:
    """
    Return the *total* number of wholesale doors worldwide that existed as of
    the provided *as_of_date* (across all geographies).

    Example usage:
        get_total_wholesale_doors("2016-04-02") -> 13502
    """
    query = "SELECT SUM(doors) FROM wholesale_doors WHERE as_of = ?"
    return int(_fetch_one(query, (as_of_date,)))


def list_available_geographies(as_of_date: str) -> List[str]:
    """
    Return the list of geography labels that have entries for *as_of_date*.
    This tool may help an agent discover valid geography filters. It is **not**
    required to answer the current question but can make reasoning paths more
    diverse.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT geography FROM wholesale_doors WHERE as_of = ?", (as_of_date,))
    rows = [row[0] for row in cur.fetchall()]
    conn.close()
    return rows
