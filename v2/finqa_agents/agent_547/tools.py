import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

# ---------- Helper (internal) ----------

def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Internal helper to execute a SELECT that returns a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return row[0]
    finally:
        conn.close()

# ---------- Public tools (visible to the agent) ----------

def list_years_with_credit_commitments() -> List[int]:
    """
    Return a list of fiscal years for which the database contains an amount
    of outstanding letters of credit and surety bonds.

    Output example: [2010, 2011, 2012]
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM credit_commitments ORDER BY year ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_letters_surety_amount_millions(year: int) -> Optional[float]:
    """
    Given a fiscal year, return the amount (in millions of dollars) of
    outstanding letters of credit and surety bonds for that year.

    If the year is not present, returns None.
    """
    return _fetch_one(
        "SELECT letters_surety_million FROM credit_commitments WHERE year = ?;",
        (year,),
    )


def list_years_with_guarantees() -> List[int]:
    """
    Return a list of fiscal years for which the database contains an amount
    of guarantees outstanding.

    Output example: [2010, 2011, 2012]
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM guarantees ORDER BY year ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_guarantees_amount_millions(year: int) -> Optional[float]:
    """
    Given a fiscal year, return the amount (in millions of dollars) of
    guarantees outstanding for that year.

    If the year is not present, returns None.
    """
    return _fetch_one(
        "SELECT guarantees_million FROM guarantees WHERE year = ?;",
        (year,),
    )


def convert_millions_to_dollars(amount_millions: float) -> float:
    """
    Utility tool that converts an amount expressed in millions of dollars to
    its full-dollar representation.

    Example: 122.0 -> 122000000.0
    """
    return amount_millions * 1_000_000
