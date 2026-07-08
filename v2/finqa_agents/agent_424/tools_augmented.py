import os
import sqlite3
from statistics import mean
from typing import List

"""
Augmented Tools Module
=====================
These functions expose *selective* read-only access to the augmented synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.
The goal is to provide building blocks – neither too coarse nor too fine – that
an agent can chain together to derive answers.  Direct full-text SQL access is
*not* offered.

IMPORTANT:  Only the functions defined in the __all__ list at the bottom are
considered public tools by the agentic framework; the rest are internal.
"""

###############################################################################
# INTERNAL HELPERS                                                            #
###############################################################################

_DB_PATH = os.environ.get("SYNTH_DB_PATH", "synthetic_finance.db")


def _get_ro_connection():
    """Return a *read-only* connection to the SQLite DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


###############################################################################
# PUBLIC TOOL FUNCTIONS                                                       #
###############################################################################

def list_years_in_range(start_year: int, end_year: int) -> List[int]:
    """Return all fiscal years between *start_year* and *end_year* (inclusive)
    for which any undistributed-earnings entry exists in the database.

    Example
    -------
    >>> list_years_in_range(2010, 2012)
    [2010, 2011, 2012]
    """
    if start_year > end_year:
        raise ValueError("start_year must be <= end_year")

    query = (
        "SELECT DISTINCT year FROM undistributed_earnings "
        "WHERE year BETWEEN ? AND ? ORDER BY year ASC;"
    )
    with _get_ro_connection() as conn:
        rows = conn.execute(query, (start_year, end_year)).fetchall()
    return [row[0] for row in rows]


def list_non_us_subsidiary_ids() -> List[int]:
    """Return IDs of subsidiaries whose *country* is *not* the United States."""
    query = (
        "SELECT subsidiaries.id "
        "FROM subsidiaries JOIN countries ON countries.id = subsidiaries.country_id "
        "WHERE countries.is_us = 0 AND subsidiaries.active = 1 "
        "ORDER BY subsidiaries.id;"
    )
    with _get_ro_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [row[0] for row in rows]


def list_us_subsidiary_ids() -> List[int]:
    """Return IDs of *domestic* (United States) subsidiaries. (May be a distraction.)"""
    query = (
        "SELECT subsidiaries.id "
        "FROM subsidiaries JOIN countries ON countries.id = subsidiaries.country_id "
        "WHERE countries.is_us = 1 AND subsidiaries.active = 1 "
        "ORDER BY subsidiaries.id;"
    )
    with _get_ro_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [row[0] for row in rows]


def get_earnings_for_subsidiary_year(subsidiary_id: int, year: int) -> float:
    """Retrieve undistributed earnings (in millions) for *subsidiary_id* and *year*.

    Raises
    ------
    ValueError
        If no record exists for the provided combination.
    """
    query = (
        "SELECT earnings_million FROM undistributed_earnings "
        "WHERE subsidiary_id = ? AND year = ?;"
    )
    with _get_ro_connection() as conn:
        row = conn.execute(query, (subsidiary_id, year)).fetchone()
    if row is None:
        raise ValueError(
            f"No undistributed-earnings record for subsidiary {subsidiary_id} in {year}."
        )
    return row[0]


def get_country_name_for_subsidiary(subsidiary_id: int) -> str:
    """Return the *country name* for the given subsidiary. (Auxiliary information.)"""
    query = (
        "SELECT countries.name "
        "FROM subsidiaries JOIN countries ON countries.id = subsidiaries.country_id "
        "WHERE subsidiaries.id = ?;"
    )
    with _get_ro_connection() as conn:
        row = conn.execute(query, (subsidiary_id,)).fetchone()
    if row is None:
        raise ValueError(f"Subsidiary {subsidiary_id} does not exist.")
    return row[0]


def compute_average_millions(values: List[float]) -> float:
    """Return the arithmetic mean of *values* rounded to one decimal place."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return round(mean(values), 1)


# --------------------------------------------------------------------------- #
# Expose the functions intended as *callable tools* for the agent.           #
# --------------------------------------------------------------------------- #

__all__ = [
    "list_years_in_range",
    "list_non_us_subsidiary_ids",
    "list_us_subsidiary_ids",
    "get_earnings_for_subsidiary_year",
    "get_country_name_for_subsidiary",
    "compute_average_millions",
]
