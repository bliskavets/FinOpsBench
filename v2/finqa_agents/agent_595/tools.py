import sqlite3
from typing import Union

# -----------------------------------------------------------------------------
# tools.py  (Step 3)
# -----------------------------------------------------------------------------
# A small toolkit that exposes a LIMITED, human-readable interface to the
# underlying synthetic_finance.db database created in step 2.  No direct SQL is
# available to the agent – instead, data access is funneled through the helper
# functions below.  Each function focuses on a very specific slice of data so
# that an agent has to compose multiple tool calls (multi-hop reasoning) to
# arrive at the final answer.
# -----------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default location – the generator writes here


def _get_connection():
    """Internal helper to obtain a read-only SQLite connection."""
    # The URI format with mode=ro stops accidental writes.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# TOOL 1: Fetch the total commitment amount for a given commitment type
# -----------------------------------------------------------------------------

def get_total_commitment_amount(commitment_type: str) -> Union[int, float]:
    """
    Return the TOTAL (all-years) dollar amount for the specified commitment
    category.  Example categories include:
      • "credit facilities"
      • "receivables securitization facility"
      • "guarantees"
      • "standby letters of credit"

    Parameters
    ----------
    commitment_type : str
        The commitment category to query (case insensitive).

    Returns
    -------
    float | int
        The total dollar amount associated with the commitment.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total FROM commitments
            WHERE LOWER(commitment_type) = LOWER(?)
            """,
            (commitment_type,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown commitment type: {commitment_type}")
        return row[0]


# -----------------------------------------------------------------------------
# TOOL 2: Fetch the amount of a commitment that expires in a specific year
# -----------------------------------------------------------------------------

def get_commitment_expiring_amount_for_year(commitment_type: str, year: int) -> Union[int, float]:
    """
    Return the dollar amount of the given commitment that is scheduled to
    expire in the provided calendar year.

    Parameters
    ----------
    commitment_type : str
        The commitment category to query (case insensitive).
    year : int
        Calendar year (e.g., 2013, 2014, 2015, …).

    Returns
    -------
    float | int
        Dollar amount expiring in the specified year.
    """
    valid_years = {2013, 2014, 2015, 2016, 2017}
    if year not in valid_years:
        raise ValueError(
            f"Year {year} not supported by this tool. Valid years: {sorted(valid_years)}"
        )

    column_name = f"y{year}"

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT {column_name} FROM commitments WHERE LOWER(commitment_type) = LOWER(?)",
            (commitment_type,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown commitment type: {commitment_type}")
        return row[0]


__all__ = [
    "get_total_commitment_amount",
    "get_commitment_expiring_amount_for_year",
]
