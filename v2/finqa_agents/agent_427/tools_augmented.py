import sqlite3
from typing import List, Tuple, Optional

"""
Augmented tool-set exposing safe, **task-focused** helpers that sit on top of
`synthetic_finance.db`.  Direct SQL access is hidden so an agent must rely on
these abstractions and chain several calls to obtain the final answer.

The schema (created by `synthetic_db_generator_augmented.py`) looks like:

    agreements (agreement_id PK, name UNIQUE)
    cost_categories (category_id PK, agreement_id FK, name UNIQUE)
    cost_components (component_id PK, category_id FK, name UNIQUE)
    cost_amounts (amount_id PK, component_id FK, year, amount_million)

All monetary figures are stored in *millions of US dollars*.

The **relevant** path to the transportation & storage numbers is:
    "Transportation and Storage Agreement"
        -> category "Transportation and Storage Costs"
            -> components "Transportation Fees" / "Storage Fees"
                -> yearly rows in `cost_amounts`

None of the tools below reveals raw SQL or table names; each tool performs a
very specific, self-contained lookup so that answering the question requires
multiple calls (≥ 2 hops).
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal) – connection handling
# ---------------------------------------------------------------------------

def _open_conn():
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_agreements() -> List[str]:
    """Return the names of all commercial agreements present in the database."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM agreements ORDER BY name;")
    result = [r[0] for r in cur.fetchall()]
    conn.close()
    return result


def get_agreement_id(agreement_name: str) -> Optional[int]:
    """Translate an agreement name into its internal identifier (or None)."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT agreement_id FROM agreements WHERE name = ?;",
        (agreement_name,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


def list_cost_categories(agreement_id: int) -> List[str]:
    """List all cost-category names that belong to a given agreement."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM cost_categories WHERE agreement_id = ? ORDER BY name;",
        (agreement_id,),
    )
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def get_category_id(category_name: str) -> Optional[int]:
    """Resolve a category name into its internal identifier (or None)."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT category_id FROM cost_categories WHERE name = ?;",
        (category_name,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


def list_components(category_id: int) -> List[str]:
    """Return the component names that fall under a specific cost category."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM cost_components WHERE category_id = ? ORDER BY name;",
        (category_id,),
    )
    comps = [r[0] for r in cur.fetchall()]
    conn.close()
    return comps


def get_component_id(component_name: str) -> Optional[int]:
    """Look up the internal id for a cost component name (or None)."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT component_id FROM cost_components WHERE name = ?;",
        (component_name,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


def get_amount_for_component(component_id: int, year: int) -> float:
    """Fetch the monetary amount for a (component, year) pair.

    Raises ValueError if the tuple is not found.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_million FROM cost_amounts
        WHERE component_id = ? AND year = ?;
        """,
        (component_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No amount available for component_id={component_id}, year={year}."
        )
    return float(row[0])


def list_years_for_component(component_id: int) -> List[int]:
    """Return a sorted list of fiscal years that have data for the component."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT year FROM cost_amounts WHERE component_id = ? ORDER BY year;",
        (component_id,),
    )
    yrs = [int(r[0]) for r in cur.fetchall()]
    conn.close()
    return yrs


def add_amounts(values: List[float]) -> float:
    """Sum up amounts (in millions) and round results to one decimal place."""
    return round(sum(values), 1)

# ---------------------------------------------------------------------------
# Convenience wrappers (optional – can be ignored by the agent)
# ---------------------------------------------------------------------------

def get_component_amount(component_name: str, year: int) -> float:
    """Direct wrapper doing name->id resolution and returning the amount."""
    comp_id = get_component_id(component_name)
    if comp_id is None:
        raise ValueError(f"Component '{component_name}' does not exist.")
    return get_amount_for_component(comp_id, year)
