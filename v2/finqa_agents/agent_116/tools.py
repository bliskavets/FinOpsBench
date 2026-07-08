import sqlite3
from typing import List, Tuple

# Path to the SQLite DB that synthetic_db_generator.py creates.
_DB_PATH = "synthetic_finance.db"

###############################################################################
# Helper section (not exposed as tools)
###############################################################################

def _fetch_one(query: str, params: Tuple):
    """Internal helper that fetches the first column of the first row for a query."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None


def _fetch_all(query: str, params: Tuple = ()):  # noqa: D401
    """Internal helper that fetches all rows for a query."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

###############################################################################
# Publicly exposed TOOL FUNCTIONS                                             #
###############################################################################

def list_investment_entities() -> List[str]:
    """
    Return a list of all entity names that have investment value records in the
    database.  Example entities: "hum", "s&p 500", "peer group".
    """
    rows = _fetch_all("SELECT DISTINCT entity FROM investment_values", ())
    return [r[0] for r in rows]


def get_entity_value_on_date(entity: str, valuation_date: str) -> float:
    """
    Retrieve the recorded investment value for a given `entity` on the specific
    `valuation_date` (ISO format YYYY-MM-DD).  The function returns the numeric
    value as a float.

    Example:
        >>> get_entity_value_on_date("hum", "2014-12-31")
        140.0
    """
    value = _fetch_one(
        """
        SELECT value FROM investment_values
        WHERE entity = ? AND valuation_date = ?
        """,
        (entity, valuation_date),
    )
    if value is None:
        raise ValueError(f"No value found for {entity} on {valuation_date}")
    return float(value)


def calculate_percentage_change(initial_value: float, later_value: float) -> float:
    """
    Calculate the percent change between two numeric values.  The result is a
    float that represents the percentage gain (positive) or loss (negative).

    For example, `initial_value = 100`, `later_value = 114` returns `14.0`.
    """
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero when calculating return.")
    return ((later_value / initial_value) - 1) * 100.0


def get_first_year_return(entity: str) -> float:
    """
    Convenience tool that returns the first-year total return (percentage) for a
    given entity.  It looks up the value at 2013-12-31 and 2014-12-31 and then
    calls `calculate_percentage_change`.
    """
    initial = get_entity_value_on_date(entity, "2013-12-31")
    first_year = get_entity_value_on_date(entity, "2014-12-31")
    return calculate_percentage_change(initial, first_year)