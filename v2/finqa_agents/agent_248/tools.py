import sqlite3
from typing import List

# All tools operate on the primary (non-augmented) database that is produced by
# `synthetic_db_generator.py`.  The generator writes the SQLite file to the
# default path ``synthetic_finance.db``; that same default is used here.  If a
# different location is desired at runtime, callers can monkey-patch the global
# DB_PATH *before* invoking any tool.
DB_PATH = "synthetic_finance.db"

#######################################################################
# Low-level helper (kept private – not exported in __all__)
#######################################################################

def _fetch_one(query: str, params: tuple):
    """Execute *query* with *params* and return the first column of the first row.

    This helper deliberately keeps the public tool surface small and narrowly
    focused on the financial concepts instead of SQL details.  Every public
    tool that needs data will call this function so that callers never need to
    worry about connections/cursors/SQL injection, etc.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s with params %s" % (query, params))
    return row[0]

#######################################################################
# Public tools
#######################################################################

def get_available_jurisdictions() -> List[str]:
    """Return a list of all unique jurisdictions present in the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT jurisdiction FROM nol_carryforwards ORDER BY jurisdiction ASC;")
    jurisdictions = [row[0] for row in cur.fetchall()]
    conn.close()
    return jurisdictions


def get_nol_amount_for_period(jurisdiction: str, years_range: str = "total") -> int:
    """Return the net operating loss amount for *jurisdiction* within *years_range*.

    Parameters
    ----------
    jurisdiction : str
        One of the jurisdiction values returned by `get_available_jurisdictions()` –
        e.g. "federal", "state", or "foreign".
    years_range : str, optional (default: "total")
        The period label exactly as stored in the database.  Using the default of
        "total" hides the table-layout detail from the agent so it can focus on
        the finance reasoning.
    """
    query = (
        "SELECT amount FROM nol_carryforwards "
        "WHERE jurisdiction = ? AND years_range = ?;"
    )
    return int(_fetch_one(query, (jurisdiction, years_range)))


def add_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of all integers in *numbers*.

    This seemingly trivial helper is exposed as a tool so that an agent must
    perform an extra hop (collect the individual NOL amounts first, **then**
    combine them) rather than retrieve the grand total in one go.
    """
    return sum(numbers)


# Define which symbols are re-exported when doing `from tools import *`
__all__ = [
    "get_available_jurisdictions",
    "get_nol_amount_for_period",
    "add_numbers",
]