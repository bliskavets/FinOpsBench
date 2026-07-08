import sqlite3
from typing import List, Tuple, Optional

"""
A richer toolset that sits on top of the *augmented* synthetic database.  The
agent no longer sees the raw SQL schema – instead it must reason with a handful
of higher-level abstractions that purposely split the task into several hops.

The relevant business knowledge encoded in the DB is scattered across two main
entities:
    • facilities            – each physical site (distribution, mixing, office …)
    • property_units        – one or more units that belong to a facility
                                (each has its own square footage & ownership)

An agent must:
    1. Identify which *facilities* are "distribution" **or** "mixing"
       (office locations are decoys).
    2. For every such facility, determine how much square footage is *leased*.
    3. Add the square footage figures to reach the final answer.

The tools below are designed to enforce that multi-step reasoning chain while
providing a few additional, irrelevant helpers that may lure a naïve strategy
into including office space (thus producing an incorrect total).
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – NOT exposed
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SELECT query against the finance DB and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# TOOLS (visible to the agent)
# ---------------------------------------------------------------------------

def list_facilities_by_classification(classification: str) -> List[str]:
    """
    Return a list of facility *location* names whose `classification` matches the
    provided value (case-insensitive).  Examples of valid classifications are
    "distribution", "mixing", and "office".

    The function returns ONLY the distinct location strings, **not** their
    square footage.  Use other tools to learn more about each returned
    facility.

    Example
    -------
    >>> list_facilities_by_classification("mixing")
    ["lakewood washington", "longview texas ( c )", "seguin texas ( c )"]
    """
    rows = _fetch_all(
        """
        SELECT location
        FROM facilities
        WHERE lower(classification) = lower(?)
        ORDER BY location
        """,
        (classification,),
    )
    return [r[0] for r in rows]


def get_total_square_footage(location: str, ownership_filter: Optional[str] = None) -> int:
    """
    Given the exact `location` name, calculate and return the total square
    footage belonging to that facility.  If `ownership_filter` is provided
    (either "owned" or "leased", case-insensitive), only units matching that
    ownership are summed; otherwise **all** units for the facility are
    included.

    The function never returns *None* – if the facility is unknown, the value 0
    is returned so that agents do not crash when they provide a misspelled
    name.

    Example
    -------
    >>> get_total_square_footage("hagerstown maryland ( b )", ownership_filter="leased")
    309000
    """
    base_query = """
        SELECT IFNULL(SUM(square_footage), 0)
        FROM property_units pu
        JOIN facilities f ON f.id = pu.facility_id
        WHERE f.location = ?
    """
    params: Tuple = (location,)
    if ownership_filter:
        base_query += " AND lower(pu.ownership) = lower(?)"
        params += (ownership_filter,)

    rows = _fetch_all(base_query, params)
    return int(rows[0][0]) if rows else 0


# ---------------------- Distractor / supplementary tools -------------------

def list_leased_office_properties() -> List[Tuple[str, int]]:
    """
    Return a list of *(location, square_footage)* tuples for **office**
    facilities that are leased.  This information is unrelated to the target
    metric (which concerns distribution & mixing facilities) but may appear
    useful at first glance.
    """
    rows = _fetch_all(
        """
        SELECT f.location, pu.square_footage
        FROM property_units pu
        JOIN facilities f ON f.id = pu.facility_id
        WHERE lower(f.classification) = 'office' AND lower(pu.ownership) = 'leased'
        ORDER BY f.location
        """
    )
    return [(loc, sqft) for loc, sqft in rows]


__all__ = [
    "list_facilities_by_classification",
    "get_total_square_footage",
    "list_leased_office_properties",  # intentionally exposed as a decoy
]
