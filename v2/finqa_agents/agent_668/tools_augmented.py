import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Optional

"""
Set of tools that operate on the *augmented* synthetic finance database.
The database file is expected to have been created by
``synthetic_db_generator_augmented.py`` and to reside at the default path
``synthetic_finance.db``.

The schema (see generator for details) normalises settlement information into
several tables.  To obtain an amount relevant to the question one has to:
    1. Find the settlement-event rows that happened in 2009.
    2. Keep only those whose jurisdiction is either "federal" or "state".
    3. From every remaining event pick the **principal** component amount.
    4. Sum the three principal amounts.

The tools below purposely expose the data in a way that encourages multi-hop
reasoning.  Some helper utilities that are *not* required for the optimal plan
are also provided to make the environment less straightforward.
"""

DB_PATH_DEFAULT = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _open_conn(db_path: Path = DB_PATH_DEFAULT):
    """Return a short-lived *read-only* SQLite connection."""
    uri = f"file:{db_path.as_posix()}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


def _fetch_one(cur, query: str, params: tuple):
    cur.execute(query, params)
    row = cur.fetchone()
    if row is None:
        raise ValueError("Query returned no rows: " + query)
    return row

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

# 1. Discovery tools ---------------------------------------------------------

def list_settlement_events(year: int) -> List[Tuple[int, str, str]]:
    """Return ``(id, jurisdiction, description)`` tuples of every settlement event
    from *year* ordered by their identifiers.  The amount components are *not*
    included – callers need to retrieve them explicitly with another tool.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT se.id, j.name, se.description
            FROM settlement_events se
            JOIN jurisdictions j ON j.id = se.jurisdiction_id
            WHERE se.year = ?
            ORDER BY se.id
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [(int(r[0]), str(r[1]), str(r[2])) for r in rows]


def get_available_component_types() -> List[str]:
    """Return the list of component-type names (principal, interest, …)."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM component_types ORDER BY id")
        rows = cur.fetchall()
    return [str(r[0]) for r in rows]


# 2. Component-level access ---------------------------------------------------

def list_components_of_event(settlement_id: int) -> List[Tuple[str, float]]:
    """Return ``(component_type, amount_million)`` pairs for *settlement_id*."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ct.name, sa.amount_million
            FROM settlement_amounts sa
            JOIN component_types ct ON ct.id = sa.component_type_id
            WHERE sa.settlement_id = ?
            ORDER BY ct.id
            """,
            (settlement_id,),
        )
        rows = cur.fetchall()
    return [(str(r[0]), float(r[1])) for r in rows]


def get_principal_amount(settlement_id: int) -> float:
    """Return only the **principal** component amount for *settlement_id*.
    Raises ``ValueError`` if such a component does not exist.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        row = _fetch_one(
            cur,
            """
            SELECT sa.amount_million
            FROM settlement_amounts sa
            JOIN component_types ct ON ct.id = sa.component_type_id
            WHERE sa.settlement_id = ? AND lower(ct.name) = 'principal'
            """,
            (settlement_id,),
        )
    return float(row[0])


# 3. Aggregation helpers (may be convenient but are *not* strictly required) -

def sum_principal_by_jurisdiction(year: int, jurisdiction: str) -> float:
    """Return the total of principal components (in millions) for *year* limited to
    settlement events that have the provided *jurisdiction* (case-insensitive).
    """
    jurisdiction = jurisdiction.lower()
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(sa.amount_million), 0)
            FROM settlement_events se
            JOIN jurisdictions j          ON j.id = se.jurisdiction_id
            JOIN settlement_amounts sa    ON sa.settlement_id = se.id
            JOIN component_types ct       ON ct.id = sa.component_type_id
            WHERE se.year = ?
              AND lower(j.name) = ?
              AND lower(ct.name) = 'principal'
            """,
            (year, jurisdiction),
        )
        (total,) = cur.fetchone()
    return float(total)


def total_interest_by_year(year: int) -> float:
    """Distractor: return the interest component total for *year*."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(sa.amount_million), 0)
            FROM settlement_events se
            JOIN settlement_amounts sa ON sa.settlement_id = se.id
            JOIN component_types ct    ON ct.id = sa.component_type_id
            WHERE se.year = ? AND lower(ct.name) = 'interest'
            """,
            (year,),
        )
        (total,) = cur.fetchone()
    return float(total)


def total_penalty_by_year(year: int) -> float:
    """Distractor: return the penalty component total for *year*."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(sa.amount_million), 0)
            FROM settlement_events se
            JOIN settlement_amounts sa ON sa.settlement_id = se.id
            JOIN component_types ct    ON ct.id = sa.component_type_id
            WHERE se.year = ? AND lower(ct.name) = 'penalty'
            """,
            (year,),
        )
        (total,) = cur.fetchone()
    return float(total)


# 4. Convenience mapping functions ------------------------------------------

def get_jurisdictions() -> List[str]:
    """Return all jurisdiction names (useful for exploratory reasoning)."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM jurisdictions ORDER BY name")
        rows = cur.fetchall()
    return [str(r[0]) for r in rows]
