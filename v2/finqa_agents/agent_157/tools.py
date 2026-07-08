import sqlite3
from typing import List, Union

"""
A minimal toolset that exposes high-level read-only operations over the
synthetic_finance.db database.  The tools are purposely defined so that an
agent can compose them in more than one step to arrive at the final answer.
Direct, unconstrained SQL access is *not* provided – each tool is an
abstraction that executes the necessary SQL internally and returns a clean
Python value.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – internal use only (not exported as a tool)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = (), db_path: str = DEFAULT_DB_PATH):
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row


def _fetch_all(query: str, params: tuple = (), db_path: str = DEFAULT_DB_PATH):
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_all_unit_types(db_path: str = DEFAULT_DB_PATH) -> List[str]:
    """Return a list with the names of every unit_type present in the
    redeemed_units table.
    """
    rows = _fetch_all("SELECT DISTINCT unit_type FROM redeemed_units ORDER BY unit_type;", db_path=db_path)
    return [r[0] for r in rows]


def get_par_value_millions(unit_type: str, db_path: str = DEFAULT_DB_PATH) -> Union[float, None]:
    """Given a unit_type (case-insensitive match) return the par value that
    was redeemed, expressed in millions.  If the unit_type does not exist
    the function returns None.
    """
    row = _fetch_one(
        "SELECT par_value_millions FROM redeemed_units WHERE lower(unit_type)=lower(?) LIMIT 1;",
        (unit_type,),
        db_path=db_path,
    )
    return row[0] if row is not None else None


def get_units_redeemed(unit_type: str, db_path: str = DEFAULT_DB_PATH) -> Union[int, None]:
    """Utility function that returns how many individual units were redeemed
    for the given class.  This tool is *not* directly required to obtain the
    answer to the target question, but it may be used by exploration-heavy
    agents.
    """
    row = _fetch_one(
        "SELECT units_redeemed FROM redeemed_units WHERE lower(unit_type)=lower(?) LIMIT 1;",
        (unit_type,),
        db_path=db_path,
    )
    return row[0] if row is not None else None
