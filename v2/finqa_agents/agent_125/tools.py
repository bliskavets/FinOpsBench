import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default location for the tiny synthetic DB


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to execute a SELECT that returns a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


# ------------------------------ PUBLIC TOOLS ------------------------------ #

def get_oci_change_for_component(component_name: str) -> float:
    """
    Retrieve the amount of Other Comprehensive Income (OCI) – i.e. the
    comprehensive income (loss) recorded during the year – for a given
    component.  The value is returned in millions of dollars.
    Example use-case:  a user wants to know how much of the year-over-year
    movement relates to a specific component such as
    "accumulated other comprehensive income".
    """
    result = _fetch_single_value(
        "SELECT oci_change FROM oci_summary WHERE component_name = ?", (component_name.lower(),)
    )
    if result is None:
        raise ValueError(f"Component '{component_name}' not found in database.")
    return result


def get_year_end_balance(component_name: str, year: int) -> float:
    """
    Return the year-end balance for a given OCI component and year.
    Currently supports year 2006 and 2007 as those are the only years stored.
    Value is expressed in millions of dollars.
    """
    if year not in (2006, 2007):
        raise ValueError("Only 2006 and 2007 are available in this synthetic DB.")

    column = "balance_2006" if year == 2006 else "balance_2007"
    result = _fetch_single_value(
        f"SELECT {column} FROM oci_summary WHERE component_name = ?",
        (component_name.lower(),),
    )
    if result is None:
        raise ValueError(f"Component '{component_name}' not found in database.")
    return result
