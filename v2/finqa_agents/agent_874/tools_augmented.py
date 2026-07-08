import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

"""
Augmented toolset for the multi-table synthetic finance DB produced by
`synthetic_db_generator_augmented.py`.

We purposefully expose **granular** helpers so that answering the target
question requires combining several tools in sequence (multi-hop
reasoning).  Higher-level shortcuts are intentionally omitted.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tool definitions (these will be visible to the agent)
# ---------------------------------------------------------------------------

def list_snapshot_dates() -> List[str]:
    """Return all snapshot dates available in the database (ISO strings)."""
    query = "SELECT as_of_date FROM obligation_snapshots ORDER BY as_of_date"
    with _get_connection() as conn:
        dates = [row[0] for row in conn.execute(query)]
    return dates


def get_snapshot_id(date_iso: str) -> Optional[int]:
    """Resolve the internal snapshot_id for a given date.

    Parameters
    ----------
    date_iso : str
        Date in ISO format YYYY-MM-DD.

    Returns
    -------
    Optional[int]
        Numerical snapshot_id or None if the date is unknown.
    """
    query = "SELECT snapshot_id FROM obligation_snapshots WHERE as_of_date = ?"
    with _get_connection() as conn:
        cur = conn.execute(query, (date_iso,))
        row = cur.fetchone()
    return row[0] if row else None


def list_obligation_types() -> List[str]:
    """Return the names of all obligation types recorded in the DB."""
    query = "SELECT type_name FROM obligation_types ORDER BY type_name"
    with _get_connection() as conn:
        types = [row[0] for row in conn.execute(query)]
    return types


def get_obligation_type_id(type_name: str) -> Optional[int]:
    """Resolve the internal type_id for a given obligation type name."""
    query = "SELECT type_id FROM obligation_types WHERE LOWER(type_name) = LOWER(?)"
    with _get_connection() as conn:
        cur = conn.execute(query, (type_name,))
        row = cur.fetchone()
    return row[0] if row else None


def fetch_amount_millions(type_id: int, snapshot_id: int) -> Optional[int]:
    """Fetch the amount (in millions) for a specific (type, snapshot) pair."""
    query = (
        "SELECT amount_millions FROM obligation_amounts "
        "WHERE type_id = ? AND snapshot_id = ?"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (type_id, snapshot_id))
        row = cur.fetchone()
    return row[0] if row else None


def get_total_obligations_amount(snapshot_id: int) -> Optional[int]:
    """Return the *grand* total contractual obligations for the snapshot.

    Internally this looks up the obligation type named exactly 'total'.
    """
    # resolve type_id of the special "total" row only once for efficiency
    total_type_id = get_obligation_type_id("total")
    if total_type_id is None:
        return None
    return fetch_amount_millions(total_type_id, snapshot_id)


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not required for the correct plan)
# ---------------------------------------------------------------------------

def get_category_total(category_name: str, date_iso: str) -> Optional[int]:
    """Return the *sum* of all obligation amounts belonging to a category on a date.

    If either the category or snapshot does not exist, returns None.
    This tool is **not** required to answer the main question but may
    appear attractive to an agent.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT SUM(oa.amount_millions)
            FROM obligation_amounts oa
            JOIN obligation_types ot  ON ot.type_id = oa.type_id
            JOIN obligation_categories oc ON oc.category_id = ot.category_id
            JOIN obligation_snapshots  os ON os.snapshot_id = oa.snapshot_id
            WHERE LOWER(oc.category_name) = LOWER(?) AND os.as_of_date = ?
            """,
            (category_name, date_iso),
        )
        row = cur.fetchone()
    return row[0] if row and row[0] is not None else None


def get_random_recent_snapshot() -> Tuple[str, int]:
    """Return an arbitrary recent snapshot (date, snapshot_id).

    Purely informational / exploratory; not useful for the target query.
    """
    query = (
        "SELECT as_of_date, snapshot_id FROM obligation_snapshots "
        "ORDER BY as_of_date DESC LIMIT 1"
    )
    with _get_connection() as conn:
        row = conn.execute(query).fetchone()
    return (row[0], row[1]) if row else ("", -1)
