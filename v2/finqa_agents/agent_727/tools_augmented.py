"""tools_augmented.py – Extended toolset for the augmented synthetic_finance.db
--------------------------------------------------------------------------
All functions defined here are meant to be *tools* exposed to the agent.  They
wrap SQL queries that operate on the richer star-schema produced by
`synthetic_db_generator_augmented.py`.

The tools purposely form several abstraction layers so that the answer cannot
be obtained in a single trivial call.  A typical successful reasoning path
would be:

1. Call `list_capex_categories_by_bucket(year=2002, bucket="capital")` → the
   agent sees that "leasing costs" and "totals" are among the returned
   categories.
2. Call `get_capex_amount_usd(year=2002, category_name="leasing costs")` and
   `get_capex_amount_usd(year=2002, category_name="totals")` → obtain the two
   raw numbers in *thousands of USD*.
3. Perform the arithmetic percentage calculation locally.

Many additional utility functions are exported to enlarge the action space and
create potential distractions (e.g. foreign–currency rows, FX rates, etc.).
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Optional

# ---------------------------------------------------------------------------
# Basic configuration
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper utilities (NOT intended to be used directly by the agent)
# ---------------------------------------------------------------------------

def _connect():
    """Return a new connection with foreign-keys enforcement on."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _fetchone(query: str, params: Tuple) -> Optional[Tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: Tuple) -> List[Tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Exported TOOL FUNCTIONS
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of all years present in the database."""
    rows = _fetchall("SELECT year FROM years ORDER BY year;", tuple())
    return [r[0] for r in rows]


def list_expenditure_buckets() -> List[str]:
    """List the distinct *bucket* labels assigned to expenditure categories
    (e.g. 'capital', 'operational').  Purely informational helper."""
    rows = _fetchall("SELECT DISTINCT bucket FROM expenditure_categories ORDER BY bucket;", tuple())
    return [r[0] for r in rows if r[0] is not None]


def list_capex_categories_by_bucket(year: int, bucket: str) -> List[str]:
    """Return the names of expenditure categories that belong to *bucket*
    (e.g. 'capital') **and** have at least one record for the specified year.
    The list is sorted alphabetically.
    """
    query = (
        """
        SELECT c.name
        FROM expenditure_categories AS c
        JOIN capex_fact           AS f ON f.category_id = c.category_id
        WHERE f.year = ? AND LOWER(c.bucket) = LOWER(?)
        GROUP BY c.name
        ORDER BY c.name;
        """
    )
    rows = _fetchall(query, (year, bucket))
    return [r[0] for r in rows]


def get_fx_rate(year: int, currency: str) -> float:
    """Return the FX rate for the specified year and currency (rate to USD).
    Mostly a distraction – *not* required for obtaining the answer because the
    relevant rows are already stored in USD.  Nevertheless, it can be useful
    in principle if the agent stumbles upon non-USD amounts.
    """
    row = _fetchone(
        "SELECT rate_to_usd FROM fx_rates WHERE year = ? AND UPPER(currency) = UPPER(?);",
        (year, currency),
    )
    if row is None:
        raise ValueError(f"FX rate for {currency.upper()} in {year} not found.")
    return row[0]


def get_capex_amount_raw(year: int, category_name: str) -> Tuple[int, str]:
    """Low-level accessor that returns a tuple *(amount, currency)* exactly as
    stored in the database (amount is in thousands, currency is the 3-letter
    code).
    """
    row = _fetchone(
        """
        SELECT f.amount, f.currency
        FROM capex_fact AS f
        JOIN expenditure_categories AS c ON c.category_id = f.category_id
        WHERE f.year = ? AND LOWER(c.name) = LOWER(?);
        """,
        (year, category_name),
    )
    if row is None:
        raise ValueError(f"No CAPEX record for category '{category_name}' in {year}.")
    return row  # type: ignore – returns (amount, currency)


def get_capex_amount_usd(year: int, category_name: str) -> int:
    """Return the amount (in *thousands of USD*) for a given year & category.

    If the stored currency is already USD, the function simply returns the raw
    amount.  Otherwise it converts using the FX rate available in *fx_rates*.
    The result is **rounded to the nearest integer** (since we are dealing
    with synthetic data in thousands).
    """
    amount, currency = get_capex_amount_raw(year, category_name)
    if currency.upper() == "USD":
        return amount
    # Otherwise, convert via FX table
    rate = get_fx_rate(year, currency)
    return round(amount * rate)


def get_random_noise_category(year: int) -> str:
    """Return a random category name that is NOT part of the core four used to
    answer the question (pure distraction).  The function still ensures that
    at least one fact row exists for the (year, category)."""
    import random

    core = {"tenant improvements", "leasing costs", "building improvements", "totals"}
    rows = _fetchall(
        """
        SELECT DISTINCT c.name
        FROM expenditure_categories AS c
        JOIN capex_fact AS f ON f.category_id = c.category_id
        WHERE f.year = ?;
        """,
        (year,),
    )
    names = [r[0] for r in rows if r[0].lower() not in core]
    if not names:
        raise ValueError("No noise categories available – DB state unexpected.")
    return random.choice(names)

# ---------------------------------------------------------------------------
# __all__ definition – only expose intended agent tools
# ---------------------------------------------------------------------------
__all__ = [
    "list_available_years",
    "list_expenditure_buckets",
    "list_capex_categories_by_bucket",
    "get_fx_rate",
    "get_capex_amount_raw",
    "get_capex_amount_usd",
    "get_random_noise_category",
]