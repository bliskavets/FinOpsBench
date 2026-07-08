import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

#######################################################################
# Low-level helper (kept private – **not** exported as a tool)         #
#######################################################################

def _run_query(query: str, params: tuple = ()):  # pragma: no cover
    """Internal helper that executes a read-only SQL query and returns all rows."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    con.close()
    return rows

#######################################################################
# Public tool definitions                                             #
#######################################################################


def list_property_types():
    """Return a list of all distinct, *meaningful* property types recorded in the portfolio.

    The synthetic finance database stores a special "totals" row that aggregates the whole
    portfolio.  This helper omits that aggregate entry because it does not represent a real
    property category.
    """
    rows = _run_query(
        """SELECT DISTINCT property_type FROM property_portfolio
            WHERE LOWER(property_type) <> 'totals'"""
    )
    # Unpack the single-column tuples and return as list of strings
    return [r[0] for r in rows]


def get_properties_count_for_type(property_type: str):
    """Return the integer number of individual properties that fall under *property_type*."""
    rows = _run_query(
        """SELECT num_properties FROM property_portfolio
            WHERE LOWER(property_type) = LOWER(?)""",
        (property_type,),
    )
    if not rows:
        raise ValueError(f"Unknown property type: {property_type}")
    return int(rows[0][0])


def get_total_properties_count():
    """Return the total number of properties in the consolidated portfolio."""
    rows = _run_query(
        """SELECT num_properties FROM property_portfolio
            WHERE LOWER(property_type) = 'totals'"""
    )
    if not rows:
        raise RuntimeError("Database is missing the aggregate 'totals' row.")
    return int(rows[0][0])