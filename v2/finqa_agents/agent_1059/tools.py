import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # Default location where the generator stores the DB

############################
# Helper (internal) method #
############################

def _fetch_one(query: str, params: tuple = ()) -> Union[None, tuple]:
    """Internal convenience wrapper around sqlite3 to fetch a single row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()

########################
# Exposed agent tools  #
########################

def list_all_property_types() -> List[str]:
    """
    Return a list of all distinct property types that appear in the consolidated
    portfolio summary (e.g. "triple-net", "outpatient medical", etc.).
    Useful when the agent needs to discover available categories before drilling
    down for more detail.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT property_type FROM portfolio_summary ORDER BY id;")
        return [row[0] for row in cur.fetchall()]

def get_pct_noi_by_property_type(property_type: str) -> str:
    """
    Given a property type (case insensitive), return the percentage of total NOI
    that this category represents, formatted as a string with a trailing "%"
    sign (e.g. "17.2%" for "outpatient medical").
    """
    row = _fetch_one(
        "SELECT pct_of_total_noi FROM portfolio_summary WHERE LOWER(property_type)=LOWER(?);",
        (property_type,),
    )
    if row is None:
        raise ValueError(f"Unknown property type: {property_type}")
    pct: float = row[0]
    return f"{pct}%"

def get_property_count(property_type: str) -> int:
    """
    Return the number of properties associated with a given property type.  While
    not strictly required to compute NOI percentages, agents may find it useful
    for cross-checking answers or for more elaborate reasoning chains.
    """
    row = _fetch_one(
        "SELECT property_count FROM portfolio_summary WHERE LOWER(property_type)=LOWER(?);",
        (property_type,),
    )
    if row is None:
        raise ValueError(f"Unknown property type: {property_type}")
    return int(row[0])