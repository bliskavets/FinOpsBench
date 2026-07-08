"""tools.py
Utility tools for interacting with the synthetic_finance.db that was
created by synthetic_db_generator.py.  Only narrowly-scoped, human-readable
helper functions are exposed.  Direct SQL access is **not** provided – the
agent must rely on these abstractions.
"""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path("synthetic_finance.db")

############################################################
# Low-level internal helper (NOT exposed to the agent)
############################################################

def _fetch_single_value(query: str, params: tuple) -> float:
    """Internal helper that runs a parameterised query and returns the first
    column of the first row as a float.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' was not found. Did you run the "
            "synthetic_db_generator.py script first?"
        )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in the database.")
        return float(row[0])

############################################################
# Tools exposed to the agent
############################################################

def list_available_years() -> List[int]:
    """
    Return a list of fiscal years for which the company disclosed the line
    item "total trade receivables".  The order of the list is ascending.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' was not found. Make sure to "
            "generate it before using the tools."
        )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM trade_receivables ORDER BY year")
        rows = cur.fetchall()
        return [int(r[0]) for r in rows]


def get_trade_receivables_amount(year: int) -> float:
    """
    Retrieve the reported amount (in millions of USD) for the line item
    "total trade receivables" for a given fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2016).

    Returns
    -------
    float
        The amount in millions USD.
    """
    return _fetch_single_value(
        "SELECT amount FROM trade_receivables WHERE year = ?", (year,)
    )


def calculate_percentage_change(current_value: float, prior_value: float) -> float:
    """
    Calculate the percentage change between two numeric values using the
    standard formula: (current - prior) / prior * 100.

    The result is returned as a *decimal* percentage (e.g., -3.8 for a
    decrease of 3.8%).  Rounding is **not** applied here so that the caller
    can decide the desired precision.
    """
    if prior_value == 0:
        raise ZeroDivisionError("Prior value is zero; cannot compute percentage change.")
    return (current_value - prior_value) / prior_value * 100
