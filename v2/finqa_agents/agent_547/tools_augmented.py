import sqlite3
from typing import List, Optional, Sequence

DB_PATH = "synthetic_finance.db"

# ---------------- internal helpers ---------------- #

def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Run a SELECT that should return a single numeric value (first column)."""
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


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------- public tools -------------------- #


def list_commitment_categories() -> List[str]:
    """
    Return the list of all commitment categories stored in the database.

    Example output: ["letters_of_credit", "surety_bonds", "guarantees_domestic", ...]
    """
    rows = _fetch_all("SELECT name FROM commitment_category ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_years_for_category(category_name: str) -> List[int]:
    """
    Given a commitment category (e.g. "letters_of_credit"), return the fiscal
    years for which the database contains an amount for that category.

    Example: list_years_for_category("letters_of_credit")  ->  [2010, 2011, 2012]
    """
    query = (
        "SELECT fy.year "
        "FROM yearly_commitment_amount yca "
        "JOIN commitment_category cc ON cc.id = yca.category_id "
        "JOIN fiscal_year fy ON fy.id = yca.year_id "
        "WHERE cc.name = ? "
        "ORDER BY fy.year ASC;"
    )
    rows = _fetch_all(query, (category_name,))
    return [row[0] for row in rows]


def get_commitment_amount_millions(year: int, category_name: str) -> Optional[float]:
    """
    Fetch the amount (in millions of USD) recorded for a specific category in a
    given fiscal year. Returns None if either the year or the category does not
    exist in the database.
    """
    query = (
        "SELECT yca.amount_mn "
        "FROM yearly_commitment_amount yca "
        "JOIN commitment_category cc ON cc.id = yca.category_id "
        "JOIN fiscal_year fy ON fy.id = yca.year_id "
        "WHERE fy.year = ? AND cc.name = ?;"
    )
    return _fetch_one(query, (year, category_name))


def get_aggregate_guarantees_millions(year: int) -> Optional[float]:
    """
    Convenience helper: return the *sum* (in millions) of domestic and
    international guarantees for the specified fiscal year.

    If either component is missing, this function returns None.
    """
    dom = get_commitment_amount_millions(year, "guarantees_domestic")
    intl = get_commitment_amount_millions(year, "guarantees_international")
    if dom is None or intl is None:
        return None
    return dom + intl


def get_total_letters_and_surety_millions(year: int) -> Optional[float]:
    """
    Convenience helper that adds together letters of credit and surety bond
    amounts for a given year (result in millions). Returns None if either
    component is missing.
    """
    loc = get_commitment_amount_millions(year, "letters_of_credit")
    sb = get_commitment_amount_millions(year, "surety_bonds")
    if loc is None or sb is None:
        return None
    return loc + sb


# --- Decoy / distracting helpers (may lure the agent) ---

def list_decoy_categories() -> List[str]:
    """Return categories that are *not* needed for the question (decoys)."""
    decoys = [
        "unused_lines",
        "lease_commitments",
        "other_credit",
    ]
    return decoys


def get_decoy_total_millions(year: int) -> Optional[float]:
    """
    Return the sum of all decoy categories for the specified fiscal year.
    This data is not useful for answering the main question but is exposed to
    make the search space larger.
    """
    total = 0.0
    for cat in list_decoy_categories():
        amt = get_commitment_amount_millions(year, cat)
        if amt is None:
            return None  # one of the decoy pieces is missing -> None
        total += amt
    return total


# --- Generic utility shared with the non-augmented toolset ---

def convert_millions_to_dollars(amount_millions: float) -> float:
    """Convert a figure expressed in millions of USD to its full-dollar value."""
    return amount_millions * 1_000_000