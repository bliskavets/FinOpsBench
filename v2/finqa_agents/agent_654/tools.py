import os
import sqlite3
from typing import List, Tuple

# By default the database is expected to live in the current working directory
# with the conventional name used in the generation step.  The path can be
# overridden by setting the environment variable `SYNTHETIC_FINANCE_DB_PATH`.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")

###########################################################################
# Helper (internal)                                                         
###########################################################################

def _get_connection() -> sqlite3.Connection:
    """Return a read-only sqlite3 connection to the synthetic finance DB."""
    # `uri=True` enables using the immutable flag so the DB is opened read-only
    # even if permissions are looser.  This is just a safety measure so that
    # tools never mutate the synthetic DB.
    uri_path = f"file:{os.path.abspath(_DB_PATH)}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)

###########################################################################
# Public tools                                                              
###########################################################################

def get_doors_by_location(location: str) -> int:
    """Return the number of wholesale segment doors for the given geography.

    Parameters
    ----------
    location : str
        The geography name (for example: "united states and canada", "europe").

    Returns
    -------
    int
        The count of doors in that geography as of April 3, 2010.
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            "SELECT doors FROM wholesale_doors WHERE LOWER(location) = LOWER(?);",
            (location,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown location: {location}")
        return row[0]


def list_all_locations() -> List[str]:
    """Return a list of all geographies available in the wholesale doors table."""
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT location FROM wholesale_doors;")
        return [r[0] for r in cur.fetchall()]


def get_total_wholesale_doors() -> int:
    """Return the total number of wholesale segment doors across all geographies."""
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT SUM(doors) FROM wholesale_doors;")
        (total,) = cur.fetchone()
        return total

###########################################################################
# What the outside world (agent) will see                                  
###########################################################################

__all__: Tuple[str, ...] = (
    "get_doors_by_location",
    "list_all_locations",
    "get_total_wholesale_doors",
)