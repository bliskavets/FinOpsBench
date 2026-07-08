import sqlite3
from typing import List, Dict

"""
Augmented toolset that works with the *augmented* version of the synthetic
finance database produced by `synthetic_db_generator_augmented.py`.
The schema is reproduced here for convenience:

TABLE balance_categories(
    category_id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL
)

TABLE balance_components(
    component_id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    category_id INTEGER NOT NULL,
    FOREIGN KEY(category_id) REFERENCES balance_categories(category_id)
)

TABLE yearly_component_balances(
    year INTEGER NOT NULL,
    component_id INTEGER NOT NULL,
    balance_millions INTEGER NOT NULL,
    PRIMARY KEY(year, component_id),
    FOREIGN KEY(component_id) REFERENCES balance_components(component_id)
)

Tools are **abstractions** on top of that schema – the agent never issues SQL
directly.  Multiple complementary tools are intentionally exposed so that an
agent may choose between shorter‐but‐opaque or longer‐but‐explicit reasoning
chains.
"""

DB_PATH = "synthetic_finance.db"  # default name used by the DB generator


# ---------------------------------------------------------------------------
# Internal helper – not exported.
# ---------------------------------------------------------------------------

def _connect():
    """Return a *read-only* connection to the SQLite DB (immutable)."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Category-level helpers
# ---------------------------------------------------------------------------

def list_available_categories() -> List[str]:
    """Return the list of *all* category names present in the database."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM balance_categories ORDER BY name;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_category_components(category_name: str) -> List[str]:
    """Return all balance component names that belong to *category_name*."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT bc.name
            FROM balance_components bc
            JOIN balance_categories c USING (category_id)
            WHERE c.name = ?
            ORDER BY bc.component_id;
            """,
            (category_name,),
        )
        rows = cur.fetchall()
    if not rows:
        raise ValueError(f"Unknown category: {category_name!r}")
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Component-level helpers
# ---------------------------------------------------------------------------

def get_component_year_end_balance(component_name: str, year: int) -> int:
    """
    Return the *year-end* balance (millions USD) for a single component.
    Raises ValueError if either component or year is missing.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ycb.balance_millions
            FROM yearly_component_balances ycb
            JOIN balance_components bc USING (component_id)
            WHERE bc.name = ? AND ycb.year = ?;
            """,
            (component_name, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Balance not found for component {component_name!r} and year {year}."
        )
    return row[0]


# ---------------------------------------------------------------------------
# Aggregated helpers (can be used as single-hop shortcuts)
# ---------------------------------------------------------------------------

def get_total_balance_for_category(category_name: str, year: int) -> int:
    """
    Return the total year-end balance for *category_name* in the specified year
    by summing all of its components.
    """
    component_names = get_category_components(category_name)
    return sum(get_component_year_end_balance(comp, year) for comp in component_names)


def list_years_with_financial_data() -> List[int]:
    """Return the sorted list of calendar years present in the database."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM yearly_component_balances ORDER BY year;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# A couple of noisy / potentially misleading helpers (non-essential).
# ---------------------------------------------------------------------------

def get_marketing_reserve_balance(year: int) -> int:
    """Return year-end balance of the *marketing_reserve* category (distractor)."""
    return get_total_balance_for_category("marketing_reserve", year)


def get_company_wide_liabilities(year: int) -> int:
    """Return the grand total of *all* components across *all* categories."""
    total = 0
    for cat in list_available_categories():
        total += get_total_balance_for_category(cat, year)
    return total


__all__ = [
    # Category-level helpers
    "list_available_categories",
    "get_category_components",
    # Component-level helpers
    "get_component_year_end_balance",
    # Aggregated helpers
    "get_total_balance_for_category",
    "list_years_with_financial_data",
    # Distractors
    "get_marketing_reserve_balance",
    "get_company_wide_liabilities",
]
