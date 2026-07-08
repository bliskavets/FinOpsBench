import sqlite3
from pathlib import Path
from typing import List

"""
Tools (augmented version)
------------------------
A richer set of abstractions that work on top of the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

The toolbox purposefully exposes **granular** helpers so that an agent is
forced to chain several calls (multi-hop reasoning) in order to arrive at the
final answer.  A few extra – yet irrelevant – helpers are also exported to add
cognitive distraction.
"""

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _checked_connection() -> sqlite3.Connection:
    """Open the SQLite database in *read-only* mode, raising a clear error if it
    is missing.  The caller is responsible for closing the connection.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' was not found. "
            "Did you run the augmented generator script?"
        )
    # URI mode=ro prevents accidental writes
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

###############################################################################
# Public tools                                                                #
###############################################################################

def list_companies() -> List[str]:
    """Return the names of all companies contained in the database."""
    conn = _checked_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name COLLATE NOCASE")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_reserve_types() -> List[str]:
    """Return all available reserve-type labels (e.g. *proved_undeveloped*)."""
    conn = _checked_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM reserve_types ORDER BY name COLLATE NOCASE")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_regions(company: str, year: int, reserve_type: str) -> List[str]:
    """List geographic regions that have data for *company*, *year* and
    *reserve_type*.
    """
    conn = _checked_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT r.name
            FROM reserve_stats rs
            JOIN companies      c ON c.company_id      = rs.company_id
            JOIN regions        r ON r.region_id       = rs.region_id
            JOIN reserve_types rt ON rt.reserve_type_id = rs.reserve_type_id
            WHERE c.name = ? AND rs.year = ? AND rt.name = ?
            ORDER BY r.name COLLATE NOCASE;
            """,
            (company, year, reserve_type),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_reserve_amount(company: str, year: int, region: str, reserve_type: str) -> int:
    """Retrieve the quantity of reserves (in MMBOE) for the specified
    *company*, *calendar year*, *region* and *reserve_type*.
    Raises a ValueError if no matching record exists.
    """
    conn = _checked_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT rs.amount_mmboe
            FROM reserve_stats rs
            JOIN companies      c  ON c.company_id      = rs.company_id
            JOIN regions        r  ON r.region_id       = rs.region_id
            JOIN reserve_types  rt ON rt.reserve_type_id = rs.reserve_type_id
            WHERE c.name = ? AND rs.year = ? AND r.name = ? AND rt.name = ?;
            """,
            (company, year, region, reserve_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data for company={company!r}, year={year}, region={region!r}, "
                f"reserve_type={reserve_type!r}."
            )
        return int(row[0])
    finally:
        conn.close()


def sum_values(values: List[int]) -> int:
    """Return the arithmetic sum of the provided list of integers."""
    return int(sum(values))


def calculate_percentage(numerator: int, denominator: int, decimals: int = 0) -> str:
    """Generic helper that converts *numerator / denominator* into a formatted
    percentage string rounded to the requested number of *decimals* (default
    0).  Example: 1 / 3 -> '33%'.  A trailing '.0' is suppressed for an integer
    representation.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    frac = 100 * numerator / denominator
    rounded = round(frac, decimals) if decimals > 0 else round(frac)
    if decimals == 0:
        rounded = int(rounded)  # strip .0
    return f"{rounded}%"

# ---------------------------------------------------------------------------
# Distractor utilities (not needed for the correct answer)                    
# ---------------------------------------------------------------------------

def get_random_financial_tip() -> str:
    """Return a random, completely irrelevant piece of financial advice.
    Added solely to misdirect inattentive agents :-)"""
    import random

    tips = [
        "Diversify your portfolio to mitigate risk.",
        "Reinvest dividends for compounded growth.",
        "Keep an emergency fund covering 6 months of expenses.",
        "Avoid emotional trading – stick to your strategy.",
    ]
    return random.choice(tips)
