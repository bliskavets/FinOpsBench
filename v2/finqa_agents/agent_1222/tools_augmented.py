"""
Expanded toolset operating on the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.
The schema (for reference only – not exposed to the agent):

    locations(id, city, state, country)
    acquisitions(id, purchase_date, description, total_price_million, location_id)
    categories(id, name)
    allocations(id, acquisition_id, category_id, amount_million)

The tools are purposely designed so that the agent has to combine several of
them to reach the final answer.  No single helper gives the percentage
outright.  Several additional "side-track" tools are included to increase the
branching factor of the search-space.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any

DB_FILE = "synthetic_finance.db"  # default DB filename

# ---------------------------------------------------------------------------
# Internal helpers ( NOT exposed as tools )
# ---------------------------------------------------------------------------

def _get_ro_conn(db_path: str = DB_FILE):
    """Return a *read-only* SQLite connection to the given database file."""
    abs_path = str(Path(db_path).resolve())  # e.g. /home/user/.../synthetic_finance.db
    return sqlite3.connect(f"file:{abs_path}?mode=ro", uri=True)


def _fetchall(query: str, params: Tuple[Any, ...] = ()):  # helper wrapper
    with _get_ro_conn() as con:
        cur = con.execute(query, params)
        rows = cur.fetchall()
    return rows


# ---------------------------------------------------------------------------
# TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------

def list_acquisitions_by_year(year: int) -> List[Dict[str, Any]]:
    """Return basic metadata of all acquisitions that occurred in *year*.

    Each element is a dictionary with keys:
        id            – primary-key integer of the acquisition
        purchase_date – ISO string YYYY-MM-DD
        description   – free-text description
    """
    rows = _fetchall(
        """
        SELECT id, purchase_date, description
        FROM acquisitions
        WHERE substr(purchase_date, 1, 4) = ?
        ORDER BY purchase_date;
        """,
        (str(year),),
    )
    return [
        {"id": r[0], "purchase_date": r[1], "description": r[2]} for r in rows
    ]


def get_purchase_month(acquisition_id: int) -> int:
    """Return the *numeric* month (1-12) for the given acquisition."""
    row = _fetchall(
        "SELECT purchase_date FROM acquisitions WHERE id = ?;", (acquisition_id,)
    )
    if not row:
        raise ValueError(f"Acquisition id {acquisition_id} not found.")
    date_str: str = row[0][0]
    return int(date_str.split("-")[1])


def get_total_price_million(acquisition_id: int) -> float:
    """Total purchase price in millions of dollars for *acquisition_id*."""
    row = _fetchall(
        "SELECT total_price_million FROM acquisitions WHERE id = ?;",
        (acquisition_id,),
    )
    if not row:
        raise ValueError(f"Acquisition {acquisition_id} not found.")
    return float(row[0][0])


def get_allocation_amount_million(acquisition_id: int, category_name: str) -> Optional[float]:
    """Return amount (millions) allocated to *category_name* for *acquisition_id*.

    If the acquisition does not have an allocation recorded under that
    category, ``None`` is returned instead of raising.
    """
    row = _fetchall(
        """
        SELECT a.amount_million
        FROM allocations a
        JOIN categories c ON c.id = a.category_id
        WHERE a.acquisition_id = ? AND c.name = ?;
        """,
        (acquisition_id, category_name),
    )
    if not row:
        return None
    return float(row[0][0])


# ------------------------- Additional (distractor) tools --------------------


def list_distinct_categories() -> List[str]:
    """Return the list of *all* allocation categories present in the database."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name;")
    return [r[0] for r in rows]


def average_allocation_amount(year: int, category_name: str) -> Optional[float]:
    """Average amount (in millions) allocated to *category_name* across *year*.

    This *looks* related to the main question but is actually a red-herring; it
    is *not* required for the correct computation, yet an incautious agent may
    consume it.
    Returns ``None`` if no matching rows exist.
    """
    rows = _fetchall(
        """
        SELECT avg(a.amount_million)
        FROM allocations a
        JOIN acquisitions ac ON ac.id = a.acquisition_id
        JOIN categories  c  ON c.id  = a.category_id
        WHERE substr(ac.purchase_date, 1, 4) = ? AND c.name = ?;
        """,
        (str(year), category_name),
    )
    val = rows[0][0]
    return None if val is None else float(val)


def list_acquisitions_by_city(city: str) -> List[int]:
    """Return acquisition ids that took place in a given *city* (distractor)."""
    rows = _fetchall(
        """
        SELECT ac.id
        FROM acquisitions ac
        JOIN locations l ON l.id = ac.location_id
        WHERE l.city = ?
        ORDER BY ac.purchase_date;
        """,
        (city,),
    )
    return [r[0] for r in rows]
