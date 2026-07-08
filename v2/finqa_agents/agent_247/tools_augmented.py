import sqlite3
from typing import List, Dict, Optional
from functools import wraps

"""
High-level tool abstractions built on top of the *augmented* synthetic_finance.db
created by synthetic_db_generator_augmented.py.

The utilities are deliberately granular so that an agent has to chain several of
them (multi-hop reasoning) to finally answer the question.

Key ideas of the abstraction layer
----------------------------------
1.  The agent must first obtain the *indicator_id* that corresponds to a human
    name or one of its aliases.
2.  With the identifier, it must retrieve the yearly numeric values **filtered
    by a particular data source** (defaulting to the authoritative *source_id =
    1*, i.e. “Annual report extracted table”).  We purposely expose the source
    filter so that an agent has to make a conscious choice; the database holds
    alternative sources with slightly different figures that would lead to an
    incorrect final answer if selected carelessly.
3.  Finally, the agent can perform maths helper functions to transform the raw
    numbers into the desired output.

No direct SQL access is provided – only these vetted tools may be invoked by
language-model agents.
"""

DB_PATH = "synthetic_finance.db"  # default path used by both generators


###############################################################################
# Utility decorator                                                           #
###############################################################################

def with_connection(func):
    """Open/close a sqlite connection around the wrapped call."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            result = func(conn, *args, **kwargs)
        finally:
            conn.close()
        return result

    return wrapper


###############################################################################
# Tools exposed to the agent                                                  #
###############################################################################

@with_connection
def find_indicator_id(conn: sqlite3.Connection, name_or_alias: str) -> Optional[int]:
    """Return the *indicator_id* matching a canonical name or any known alias.

    If nothing matches, ``None`` is returned.
    """
    cur = conn.cursor()
    # First attempt: exact match on canonical name (case-insensitive)
    cur.execute(
        """
        SELECT indicator_id FROM indicators WHERE lower(name) = lower(?)
        """,
        (name_or_alias,),
    )
    row = cur.fetchone()
    if row:
        return int(row[0])

    # Second attempt: look up in the alias table
    cur.execute(
        """
        SELECT indicator_id FROM indicator_aliases WHERE lower(alias) = lower(?)
        """,
        (name_or_alias,),
    )
    row = cur.fetchone()
    if row:
        return int(row[0])

    return None


@with_connection
def list_known_sources(conn: sqlite3.Connection) -> List[Dict]:
    """Return a list with all available data sources ("source_id" & "description")."""
    cur = conn.cursor()
    cur.execute("SELECT source_id, description FROM sources ORDER BY source_id;")
    return [
        {"source_id": int(row[0]), "description": row[1]} for row in cur.fetchall()
    ]


@with_connection
def get_indicator_value(conn: sqlite3.Connection, indicator_id: int, year: int, source_id: int = 1) -> float:
    """Fetch the numeric *value* for a specific (indicator, year, source).

    Parameters
    ----------
    indicator_id : int
        Identifier obtained via ``find_indicator_id``.
    year : int
        Calendar year of interest.
    source_id : int, default 1
        Which data source to pick.  The default corresponds to the annual
        report table (the authoritative source for our target answer).
    """
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM indicator_values
         WHERE indicator_id = ? AND year = ? AND source_id = ?
        """,
        (indicator_id, year, source_id),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Value not found for indicator_id={indicator_id}, year={year}, source_id={source_id}."
        )
    return float(row[0])


###############################################################################
# Mathematical helper                                                         #
###############################################################################

def compute_percent_change(start_value: float, end_value: float) -> float:
    """Generic percent change utility (positive for an increase)."""
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing percent change.")
    return (end_value - start_value) / start_value * 100.0
