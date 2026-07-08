import sqlite3
from pathlib import Path
from typing import List, Tuple

# Default location of the SQLite database that synthetic_db_generator.py creates.
DB_PATH = Path("synthetic_finance.db")

######################################################################
# Internal helper (NOT exposed as a tool)                            #
######################################################################

def _query_db(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a read-only SQL query against the synthetic DB and return rows."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' was not found. Have you run synthetic_db_generator.py?"
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

######################################################################
# Exposed tools                                                      #
######################################################################

def list_available_categories() -> List[str]:
    """
    Return a list of obligation categories that exist in the synthetic finance
    database.  Useful for discovery when an agent does not know exact category
    spelling.
    """
    rows = _query_db("SELECT DISTINCT category FROM obligations ORDER BY category;")
    return [r[0] for r in rows]


def get_amounts_2013_2015(category: str) -> List[Tuple[int, float]]:
    """
    Retrieve (year, amount) pairs for the given category restricted to the years
    2013-2015 (inclusive).

    Parameters
    ----------
    category : str
        The textual identifier of the obligation category exactly as stored in
        the DB (see list_available_categories for discovery).

    Returns
    -------
    List[Tuple[int, float]]
        A list of (year, amount) tuples sorted by year ascending.
    """
    rows = _query_db(
        "SELECT year, amount FROM obligations WHERE category = ? AND year BETWEEN 2013 AND 2015 ORDER BY year;",
        (category,),
    )
    return [(int(year), float(amount)) for year, amount in rows]


def get_amounts_2016_2017(category: str) -> List[Tuple[int, float]]:
    """
    Retrieve (year, amount) pairs for the given category restricted to the years
    2016-2017 (inclusive).

    Splitting the time range across two helper tools forces the reasoning chain
    to merge information from multiple sources in order to compute multi-year
    statistics such as a mathematical range.
    """
    rows = _query_db(
        "SELECT year, amount FROM obligations WHERE category = ? AND year BETWEEN 2016 AND 2017 ORDER BY year;",
        (category,),
    )
    return [(int(year), float(amount)) for year, amount in rows]
