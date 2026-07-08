"""tools_augmented.py

A richer toolset that works on the augmented synthetic finance database
(synthetic_finance.db).  Some tools are helpful for answering the question,
others are merely auxiliary / potentially distracting.  None of the tools
expose raw SQL; they provide controlled, semantically-meaningful access.
"""

import sqlite3
from typing import List, Optional, Tuple

_DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[str] = None):
    """Return a *read-only* connection to the sqlite database."""
    path = db_path or _DB_PATH
    conn = sqlite3.connect(path)
    return conn


def _fetch_one(query: str, params: Tuple, db_path: Optional[str] = None):
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple = tuple(), db_path: Optional[str] = None):
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Publicly-exposed tools
# ---------------------------------------------------------------------------

def list_financial_items(db_path: Optional[str] = None) -> List[str]:
    """Return a list of all canonical balance-sheet / income-statement item names
    stored in the database."""
    rows = _fetch_all("SELECT item_name FROM items ORDER BY item_name;", tuple(), db_path)
    return [r[0] for r in rows]


def resolve_item_alias(name_or_alias: str, db_path: Optional[str] = None) -> str:
    """Given either an *exact* canonical name OR a known alias, return the
    canonical item name.

    Raises
    ------
    ValueError if the alias cannot be resolved.
    """
    # First, try direct match
    row = _fetch_one(
        "SELECT item_name FROM items WHERE item_name = ?;", (name_or_alias,), db_path
    )
    if row:
        return row[0]

    # Else try aliases table
    row = _fetch_one(
        "SELECT items.item_name FROM item_aliases JOIN items USING(item_id) WHERE alias = ?;",
        (name_or_alias,),
        db_path,
    )
    if row:
        return row[0]

    raise ValueError(f"Unknown item name/alias: {name_or_alias}")


def list_reporting_units(db_path: Optional[str] = None) -> List[str]:
    """Return all reporting unit names (e.g. consolidated, regional) in sorted order."""
    rows = _fetch_all("SELECT unit_name FROM reporting_units ORDER BY unit_name;", db_path=db_path)
    return [r[0] for r in rows]


def amount_millions(
    item_name_or_alias: str,
    unit_name: str,
    fiscal_year: int,
    db_path: Optional[str] = None,
) -> int:
    """Retrieve a numeric fact (amount in millions of dollars).

    Parameters
    ----------
    item_name_or_alias : str
        Canonical name or alias of the financial item.
    unit_name : str
        Exact name of the reporting unit (e.g. "Citigroup – Consolidated").
    fiscal_year : int
        The year end (e.g. 2008).
    db_path : str, optional
        Alternative location of the sqlite database.
    """
    canonical_name = resolve_item_alias(item_name_or_alias, db_path)

    item_id_row = _fetch_one(
        "SELECT item_id FROM items WHERE item_name = ?;", (canonical_name,), db_path
    )
    if item_id_row is None:
        raise ValueError(f"Item not found after resolution: {canonical_name}")
    item_id = item_id_row[0]

    unit_id_row = _fetch_one(
        "SELECT unit_id FROM reporting_units WHERE unit_name = ?;", (unit_name,), db_path
    )
    if unit_id_row is None:
        raise ValueError(f"Reporting unit not recognised: {unit_name}")
    unit_id = unit_id_row[0]

    row = _fetch_one(
        """
        SELECT amount_millions
        FROM amounts
        WHERE item_id = ? AND unit_id = ? AND fiscal_year = ? AND audited = 1;
        """,
        (item_id, unit_id, fiscal_year),
        db_path,
    )
    if row is None:
        raise ValueError(
            f"No audited figure for {canonical_name}, {unit_name}, {fiscal_year}"
        )
    return int(row[0])


def difference_millions(later_year_value: int, earlier_year_value: int) -> int:
    """Utility arithmetic helper returning ``later_year_value − earlier_year_value``."""
    return later_year_value - earlier_year_value


# ---------------------------------------------------------------------------
# Potentially distracting / decoy helpers (still public)
# ---------------------------------------------------------------------------

def random_financial_fact(db_path: Optional[str] = None) -> str:
    """Return a random (item, unit, year, amount) triple purely for distraction.
    Not useful for the current question but might lure a naïve agent."""
    row = _fetch_one(
        """
        SELECT items.item_name,
               reporting_units.unit_name,
               fiscal_year,
               amount_millions
        FROM amounts
        JOIN items USING(item_id)
        JOIN reporting_units USING(unit_id)
        ORDER BY RANDOM()
        LIMIT 1;
        """,
        tuple(),
        db_path,
    )
    if row:
        return (
            f"{row[0]} for {row[1]} in {row[2]} was reported at {row[3]} million USD."
        )
    return "No data available."
