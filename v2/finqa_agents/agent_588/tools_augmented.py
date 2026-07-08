"""
Augmented tool-set for interacting with the *augmented* synthetic finance
SQLite database that is produced by `synthetic_db_generator_augmented.py`.

The functions exposed here constitute the ONLY interface an agent will have to
query financial data.  All raw SQL is hidden away so the agent must chain these
high-level utilities in order to reason its way to the final answer.

Important implementation notes:
• Currency units are stored in *millions* – callers should be aware of that.
• All helpers default to opening `synthetic_finance.db` in the current working
  directory, but an alternative path can be supplied when embedding these
  tools elsewhere.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------
_DB_NAME = "synthetic_finance.db"

def _connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Return a sqlite3 connection to the synthetic finance database."""
    return sqlite3.connect(str(db_path or _DB_NAME))

# ---------------------------------------------------------------------------
# PUBLIC TOOLS  –  The functions below are visible to the agent
# ---------------------------------------------------------------------------

def list_all_categories() -> List[str]:
    """Return a lexicographically sorted list of all component categories."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM component_categories ORDER BY name COLLATE NOCASE")
    categories = [r[0] for r in cur.fetchall()]
    conn.close()
    return categories


def list_components_by_category(category_name: str) -> List[str]:
    """Return component names that belong to the given `category_name`.

    Matching against `category_name` is case-insensitive.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.name
        FROM components c
        JOIN component_categories cat ON cat.id = c.category_id
        WHERE lower(cat.name) = lower(?)
        ORDER BY c.name COLLATE NOCASE
        """,
        (category_name,),
    )
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_component_balance(component_name: str, year: int) -> float:
    """Return the reported balance for a specific component and fiscal year.

    The value is expressed in *millions* of the reporting currency.  A
    ValueError is raised if the requested data is absent.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT b.amount
        FROM components c
        JOIN component_balances b ON b.component_id = c.id
        JOIN fiscal_years y        ON y.id = b.fiscal_year_id
        WHERE lower(c.name) = lower(?) AND y.year = ?
        """,
        (component_name, year),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"No balance found for component '{component_name}' in fiscal year {year}."
        )
    return float(row[0])


def get_balances_by_category(category_name: str, year: int) -> Dict[str, float]:
    """Return a mapping {component_name: balance} for all components in *category*.

    Useful when the caller wants an overview of every OCI line item belonging to
    a particular classification.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.name, b.amount
        FROM components c
        JOIN component_categories cat ON cat.id = c.category_id
        JOIN component_balances b  ON b.component_id = c.id
        JOIN fiscal_years y        ON y.id = b.fiscal_year_id
        WHERE lower(cat.name) = lower(?) AND y.year = ?
        """,
        (category_name, year),
    )
    results = {name: amt for name, amt in cur.fetchall()}
    conn.close()
    return results


def get_reported_aoci(year: int) -> float:
    """Convenience wrapper that fetches the *reported* AOCI figure for `year`."""
    return get_component_balance("accumulated other comprehensive income", year)


def get_unrecognized_pension_items(year: int) -> Dict[str, float]:
    """Return the separate unrecognized pension-related balances for `year`.

    Specifically picks the components whose names start with the string
    "unrecognized" inside the broader "Pension related" category.  The function
    intentionally does *not* aggregate the numbers so that an agent must reason
    through an additional arithmetic step.
    """
    pension_balances = get_balances_by_category("Pension related", year)
    return {
        name: amt
        for name, amt in pension_balances.items()
        if name.lower().startswith("unrecognized")
    }

# ---------------------------------------------------------------------------
# Distractor / supplementary helpers – not required for the target task
# ---------------------------------------------------------------------------

def get_random_metric() -> float:
    """Return a completely irrelevant constant – included purely as noise."""
    return 3.14159


def calculate_total_balance(component_names: List[str], year: int) -> float:
    """Utility that sums the balance for each component in `component_names`."""
    return sum(get_component_balance(name, year) for name in component_names)
