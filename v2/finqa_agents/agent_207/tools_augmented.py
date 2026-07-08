import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
A richer toolset designed for the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The database schema of interest:

acquisitions(id, target_name, acquisition_date, industry)
acquisition_totals(acquisition_id, currency, amount_million)
payment_methods(id, acquisition_id, method, amount_million)
consideration_components(id, acquisition_id, component_name, amount_million)

All monetary fields are stored in *millions of USD*.  Every tool explicitly
mentions the unit it returns so that an agent can combine outputs correctly.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")  # default location


def _connect():
    """Return a *read-only* SQLite connection to the synthetic DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at '{_DB_PATH.resolve()}'. Run the DB generator first."
        )
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def list_all_acquisitions() -> List[str]:
    """Return an alphabetically-sorted list with the names of every acquisition in the database."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT target_name FROM acquisitions ORDER BY target_name ASC")
        return [row[0] for row in cur.fetchall()]


def get_total_consideration_millions(acquisition_name: str) -> float:
    """Return the aggregate consideration (in *millions* USD) for the specified acquisition.

    The *acquisition_name* match is case-insensitive.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT at.amount_million
            FROM acquisition_totals at
            JOIN acquisitions a ON a.id = at.acquisition_id
            WHERE LOWER(a.target_name) = LOWER(?)
            """,
            (acquisition_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Acquisition '{acquisition_name}' not found or total not recorded.")
        return float(row[0])


def list_payment_methods(acquisition_name: str) -> List[str]:
    """Return a list of payment *method* labels present for the given acquisition.

    Example return value: ["cash", "stock", "contingent", ...]
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT pm.method
            FROM payment_methods pm
            JOIN acquisitions a ON a.id = pm.acquisition_id
            WHERE LOWER(a.target_name) = LOWER(?)
            ORDER BY pm.method ASC
            """,
            (acquisition_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_payment_amount_millions(acquisition_name: str, method: str) -> float:
    """Return the dollar amount (in *millions* USD) that was paid using *method* for the acquisition."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT pm.amount_million
            FROM payment_methods pm
            JOIN acquisitions a ON a.id = pm.acquisition_id
            WHERE LOWER(a.target_name) = LOWER(?)
              AND LOWER(pm.method) = LOWER(?)
            """,
            (acquisition_name, method),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Payment method '{method}' not found for acquisition '{acquisition_name}'."
            )
        return float(row[0])

# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def list_consideration_components(acquisition_name: str) -> List[str]:
    """Return the component names from *consideration_components* for the acquisition.

    Provided mostly for distraction/testing; not required for the shortest path
    to the target answer.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT component_name
            FROM consideration_components cc
            JOIN acquisitions a ON a.id = cc.acquisition_id
            WHERE LOWER(a.target_name) = LOWER(?)
            ORDER BY component_name
            """,
            (acquisition_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_component_amount_millions(acquisition_name: str, component_name: str) -> float:
    """Return the value (in millions USD) for a specific *consideration component*.

    Another supplementary tool – may or may not be useful depending on the
    solution strategy chosen by the agent.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cc.amount_million
            FROM consideration_components cc
            JOIN acquisitions a ON a.id = cc.acquisition_id
            WHERE LOWER(a.target_name) = LOWER(?)
              AND LOWER(cc.component_name) = LOWER(?)
            """,
            (acquisition_name, component_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Component '{component_name}' not found for acquisition '{acquisition_name}'."
            )
        return float(row[0])
