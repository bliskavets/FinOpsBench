import sqlite3
from typing import List, Dict

# NOTE: All tools operate on the SQLite database created by ``synthetic_db_generator.py``.
# By default, that database is expected to live in the file ``synthetic_finance.db`` in the
# current working directory.  If you want to run the tools against a different location you
# may set the environment variable ``SYNTHETIC_FINANCE_DB`` to the desired path.

import os

DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

#######################################################################
# Low-level helper (NOT exposed to the agent)                         #
#######################################################################

def _query_db(query: str, params: tuple = ()):  # pragma: no cover
    """Internal helper that runs the provided SQL query and returns all rows."""
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

#######################################################################
# Tools exposed to the agent                                          #
#######################################################################

def list_contractual_obligation_categories() -> List[str]:
    """Return a list with the names of every contractual-obligation category that
    exists in the database.  Example return value::
        ["long-term debt", "operating leases", ...]
    This is useful if you first need to discover what kind of obligations are recorded.
    """
    rows = _query_db("SELECT category FROM contractual_obligations WHERE category NOT NULL;")
    return [r[0] for r in rows]


def get_obligation_total(category: str) -> float:
    """Return the *total* (numeric, in millions) for the given contractual-obligation
    category.  The lookup is case-insensitive.  If the category does not exist an
    exception is raised.

    Example::
        >>> get_obligation_total("operating leases")
        134.3
    """
    rows = _query_db(
        "SELECT total FROM contractual_obligations WHERE lower(category) = lower(?) LIMIT 1;",
        (category,),
    )
    if not rows:
        raise ValueError(f"Category '{category}' not found in contractual obligations table.")
    return float(rows[0][0])


def calculate_percentage(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Utility tool that converts a *numerator* and a *denominator* into a percentage.
    If *round_to_int* is True (default) the percentage is rounded to the nearest integer
    and returned as a string with the '%' symbol appended.  This enables a purely
    declarative, tool-based approach where the agent does not need to write arithmetic
    in-prompt.

    Example::
        >>> calculate_percentage(134.3, 591.6)
        '23%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    pct = (numerator / denominator) * 100.0
    pct = round(pct) if round_to_int else pct
    return f"{pct}%" if round_to_int else f"{pct}"
