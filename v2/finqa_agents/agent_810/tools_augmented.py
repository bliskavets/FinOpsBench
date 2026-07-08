import sqlite3
from typing import List, Dict, Any, Tuple

"""
-----------------------------------------------------------------------------
 tools_augmented.py
-----------------------------------------------------------------------------
High-level domain specific helper functions an agent can call when reasoning
about Entergy’s amortisation figures.  The agent is **not** exposed to raw SQL –
only to the semantic abstractions below.

The augmented database (synthetic_finance.db) created in the previous step
contains two main tables relevant for the original question:
    1. amortization_summary      – very small, maps summary_id → category
    2. amortization_yearly       – rows of (summary_id, fiscal_year, amount)

An agent needs to:
    • discover the correct summary (historical amortisation)
    • collect the years inside that summary
    • pull the amounts for the latest three years
    • add them up on its own.

Several extra tools that surface unrelated information are also provided to
increase the branching factor and make tool selection harder.
-----------------------------------------------------------------------------"""

_DB_PATH = "synthetic_finance.db"  # default path expected by evaluation harness

###############################################################################
# Internal helpers (not visible as tools)                                     #
###############################################################################

def _connect() -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite database."""
    # URI mode readonly – avoids accidental writes from the agent.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

###############################################################################
# PRIMARY TOOLS – sufficient to solve the task                                #
###############################################################################

def list_amortization_summaries() -> List[Tuple[int, str]]:
    """
    Return all amortisation summary buckets that exist.

    Each element in the returned list is a tuple: (summary_id:int, category:str)
    Example:
        >>> list_amortization_summaries()
        [(1, 'Historical amortization to revenue'),
         (2, 'Future amortization schedule')]
    """
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT summary_id, category FROM amortization_summary ORDER BY summary_id;"
        )
        return cur.fetchall()
    finally:
        conn.close()


def get_years_in_summary(summary_id: int) -> List[int]:
    """
    Given a summary_id (from list_amortization_summaries), return **all** fiscal
    years that belong to that bucket, sorted ascending.

    Example:
        >>> get_years_in_summary(1)
        [2000, 2001, ..., 2009]
    """
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT fiscal_year FROM amortization_yearly WHERE summary_id = ? ORDER BY fiscal_year ASC;",
            (summary_id,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_amortized_amount_for_year(year: int) -> int:
    """
    Fetch the amount (in millions) amortised to revenue for a specific «year».
    The same year may appear in different summaries; this tool always returns
    the *aggregate* amount for that year across all summaries (which is safe
    because each year currently appears once).  Raises ValueError if year not
    present.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT SUM(amount_millions) FROM amortization_yearly WHERE fiscal_year = ?;",
            (year,),
        )
        res = cur.fetchone()
        if res is None or res[0] is None:
            raise ValueError(f"No amortization data for year {year}.")
        return int(res[0])
    finally:
        conn.close()

###############################################################################
# DISTRACTOR TOOLS – not needed to answer the question                        #
###############################################################################

def get_plant_asset_value(plant_name: str) -> int:
    """Return the recorded asset value (in millions) for a given nuclear plant."""
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT asset_value_mil FROM plant_assets WHERE plant_name = ?;",
            (plant_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown plant {plant_name}.")
        return row[0]
    finally:
        conn.close()


def get_liability_amount(liability_type: str) -> int:
    """Return the amount (in millions) for a particular type of liability."""
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT amount_millions FROM liabilities WHERE liability_type = ?;",
            (liability_type,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown liability type {liability_type}.")
        return row[0]
    finally:
        conn.close()


def list_random_metrics() -> List[Tuple[str, float]]:
    """Return a list of arbitrary financial metrics (name, value)."""
    conn = _connect()
    try:
        cur = conn.execute("SELECT metric_name, metric_value FROM random_metrics;")
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# Toolkit aggregator                                                           #
###############################################################################

def get_toolkit() -> Dict[str, Any]:
    """Return a mapping from human-readable tool name to its callable."""
    return {
        # Core tools
        "list_amortization_summaries": list_amortization_summaries,
        "get_years_in_summary": get_years_in_summary,
        "get_amortized_amount_for_year": get_amortized_amount_for_year,
        # Distractions
        "get_plant_asset_value": get_plant_asset_value,
        "get_liability_amount": get_liability_amount,
        "list_random_metrics": list_random_metrics,
    }
