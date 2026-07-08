"""
Tools for interacting with the augmented synthetic finance database.
Every function defined below is intended to be exposed as a callable tool
for an LLM-style agent.  None of the tools expose raw SQL; instead they
encapsulate the necessary queries and perform minimal post-processing so
that the agent has to combine several calls (multi-hop reasoning) to
obtain the final answer.

The database file is expected to be located at the default path produced
by `synthetic_db_generator_augmented.py`, namely `synthetic_finance.db`.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Union

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SQL statement and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Tuple | None:
    """Run a read-only SQL statement and return the first row or None."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# Public tool definitions
# ---------------------------------------------------------------------------

def list_payment_categories() -> List[str]:
    """Return a list of all payment category names present in the database."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name")
    return [r[0] for r in rows]


def get_payment_amount(category_name: str, year: int) -> float:
    """Return the *aggregated* payment amount (in millions) for a given
    category and year.

    Parameters
    ----------
    category_name : str
        Ex: "deferred acquisition payments".
    year : int
        Calendar year (e.g. 2019).
    """
    row = _fetchone(
        """
        SELECT p.amount
        FROM payments AS p
        JOIN categories AS c USING(category_id)
        WHERE c.name = ? AND p.year = ?
        """,
        (category_name, year),
    )
    if row is None:
        raise KeyError(f"No aggregated payment found for {category_name} in {year}.")
    return row[0]


def get_all_years_for_category(category_name: str) -> List[int]:
    """Return a sorted list of distinct years for which aggregated payment
    data exists for the specified category."""
    rows = _fetchall(
        """
        SELECT DISTINCT p.year
        FROM payments AS p
        JOIN categories AS c USING(category_id)
        WHERE c.name = ?
        ORDER BY p.year
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def list_subsidiaries() -> List[str]:
    """Return the names of all subsidiaries stored in the DB."""
    rows = _fetchall("SELECT name FROM subsidiaries ORDER BY name")
    return [r[0] for r in rows]


def get_subsidiary_payment(subsidiary_name: str, category_name: str, year: int) -> float:
    """Return the payment amount recorded for a single subsidiary, given
    the category and year.  Raises KeyError if the triple is not found."""
    row = _fetchone(
        """
        SELECT sp.amount
        FROM subsidiary_payments AS sp
        JOIN subsidiaries  AS s USING(subsidiary_id)
        JOIN categories    AS c USING(category_id)
        WHERE s.name = ? AND c.name = ? AND sp.year = ?
        """,
        (subsidiary_name, category_name, year),
    )
    if row is None:
        raise KeyError(
            f"No subsidiary payment found for {subsidiary_name} – {category_name} – {year}."
        )
    return row[0]


def sum_numbers(values: List[Union[int, float]]) -> float:
    """Return the arithmetic sum of a list of numeric values (helper tool).
    Deliberately provided so an agent can aggregate subsidiary-level data
    rather than relying solely on aggregated figures.
    """
    return float(sum(values))


def calculate_absolute_difference(a: Union[int, float], b: Union[int, float]) -> float:
    """Return |a − b| as a float (helper arithmetic tool)."""
    return abs(a - b)

# ---------------------------------------------------------------------------
# Distraction / noise tools – realistic but not needed for the task.
# ---------------------------------------------------------------------------

def get_currency_rate(year: int, currency_code: str) -> float:
    """Return the spot FX rate (currency → USD) stored for the given year.
    This data is unrelated to the main question but is provided to make the
    toolset larger and potentially confusing.
    """
    row = _fetchone(
        "SELECT rate_to_usd FROM currency_rates WHERE year = ? AND currency = ?",
        (year, currency_code.upper()),
    )
    if row is None:
        raise KeyError(f"No FX rate found for {currency_code} in {year}.")
    return row[0]


def fetch_notes_metadata(section_keyword: str) -> List[str]:
    """Retrieve bodies of note sections whose textual *section* field matches
    the given keyword (case-insensitive, LIKE search).  Pure distraction.
    Returns a list of matching text blobs (may be empty)."""
    pattern = f"%{section_keyword.lower()}%"
    rows = _fetchall(
        "SELECT body FROM notes_metadata WHERE LOWER(section) LIKE ?",
        (pattern,),
    )
    return [r[0] for r in rows]
