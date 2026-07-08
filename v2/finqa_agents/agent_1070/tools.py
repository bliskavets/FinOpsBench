import sqlite3
from functools import lru_cache
from typing import List

"""
Tools for querying the synthetic finance database created in the previous step.
Every function here is intended to be exposed as a callable tool to a language
model.  No function allows arbitrary SQL execution – each provides a narrow,
semantically-meaningful slice of the underlying data so that multiple calls are
required to obtain the final answer.

All helper functions create their own read-only SQLite connection (the database
is tiny, so the overhead is negligible) and close it immediately after the
query completes.  Connection creation is hidden from the agent; the agent can
only invoke the higher-level abstractions defined below.
"""

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers – NOT intended to be exposed as tools.  They are kept here
# simply to minimise code duplication.
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple = ()):  # pragma: no cover
    """Utility to fetch a single scalar result from the database."""
    con = sqlite3.connect(_DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("Query returned no result: %s" % sql)
        return row[0]
    finally:
        con.close()

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_all_geographic_locations() -> List[str]:
    """Return the list of geographic locations stored in the distribution table.

    Example usage: The agent can inspect what locations exist before deciding
    which one to request data for.  Not strictly needed for the answer, but
    encourages an extra hop in the reasoning chain.
    """
    con = sqlite3.connect(_DB_PATH)
    try:
        cur = con.cursor()
        cur.execute("SELECT DISTINCT location FROM distribution_doors")
        return [row[0] for row in cur.fetchall()]
    finally:
        con.close()


def get_doors_for_location(location: str) -> int:
    """Return the number of doors for a given geographic *location*.

    If the location does not exist an exception is raised.
    """
    return int(
        _query_single_value(
            "SELECT doors FROM distribution_doors WHERE location = ?", (location,)
        )
    )


def get_total_worldwide_doors() -> int:
    """Return the worldwide total number of doors (convenience wrapper).

    Internally this is just an alias for get_doors_for_location("total")
    but provides a clearer semantic for the agent and forces one more explicit
    decision point.
    """
    return get_doors_for_location("total")


def compute_percentage(part: int, whole: int, *, round_to_int: bool = True) -> str:
    """Compute *part* divided by *whole* expressed as a percentage.

    Args:
        part: Numerator.
        whole: Denominator.
        round_to_int: If True (default) the result is rounded to the nearest
            whole number; otherwise two decimal places are used.

    Returns:
        A string like "60%" (rounded) or "60.00%" (exact to two decimals).
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` must be non-zero to compute percentage")
    pct = (part / whole) * 100
    if round_to_int:
        pct = round(pct)
        return f"{pct}%"
    else:
        return f"{pct:.2f}%"