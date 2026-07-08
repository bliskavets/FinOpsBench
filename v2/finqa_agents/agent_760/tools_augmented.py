"""tools_augmented.py

Augmented toolset that works with the more elaborate synthetic_finance.db
created by synthetic_db_generator_augmented.py.  The goal of this module is
*not* to expose the raw database schema but to provide a handful of high level
functions that an LLM-based agent can invoke to gradually collect and combine
the information required to answer the question.

NOTE:  No single tool by itself is sufficient to obtain the final answer.  The
agent will need to (1) inspect the available award categories, (2) pick the two
relevant ones mentioned in the scenario description, (3) query the vested
fair-value amounts for 2013 and 2012 for each category, and finally (4) add all
four retrieved values together.
"""

import sqlite3
from typing import List, Dict, Union

_DB_PATH = "synthetic_finance.db"  # location expected by the rest of the env


# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools – no leading underscore in the name)
# ---------------------------------------------------------------------------

def _get_connection():
    """Open a *read-only* connection to the SQLite DB."""
    # URI with immutable=1 prevents accidental writes for additional safety
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def list_award_categories(with_description: bool = False) -> List[Union[str, Dict[str, str]]]:
    """
    Return a list of available award categories present in the database.

    Parameters
    ----------
    with_description : bool, optional (default=False)
        If True, returns a list of dictionaries where each dictionary contains
        both the *name* (string to be used in subsequent tool calls) and its
        human-readable *description*.

    Examples
    --------
    >>> list_award_categories()
    ['incentive_unit', 'restricted_stock', 'options', 'cash_bonus', 'deferred_stock_unit']

    >>> list_award_categories(with_description=True)[0]
    {'name': 'incentive_unit', 'description': 'Incentive / performance unit share awards'}
    """
    query = "SELECT name, description FROM award_categories ORDER BY name"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()

    if with_description:
        return [{"name": n, "description": d} for n, d in rows]
    else:
        return [n for n, _ in rows]


def get_vested_fair_value(category_name: str, year: Union[int, str]) -> float:
    """
    Retrieve the *total fair value* (in USD millions) that VESTED during the
    specified *year* for the given *award category*.

    Parameters
    ----------
    category_name : str
        One of the names returned by `list_award_categories()`.
    year : int or str
        Calendar year of interest (e.g. 2013).

    Raises
    ------
    ValueError if no record exists for the given (category, year).

    Examples
    --------
    >>> get_vested_fair_value('restricted_stock', 2013)
    33.0
    """
    year_int = int(year)
    sql = (
        "SELECT av.fair_value_million "
        "FROM award_vestings av JOIN award_categories ac ON av.category_id = ac.id "
        "WHERE ac.name = ? AND av.year = ?"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (category_name, year_int))
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No vesting information for category '{category_name}' in year {year_int}.")
    return float(row[0])


def add_numbers(a: Union[int, float, str], b: Union[int, float, str]) -> float:
    """
    Simple arithmetic helper: returns *a + b* as a floating-point number.
    Provided so the agent can combine partial numeric results.

    Example
    -------
    >>> add_numbers(63, 55)
    118.0
    """
    try:
        return float(a) + float(b)
    except Exception as exc:
        raise ValueError("Both arguments to add_numbers must be numeric.") from exc
