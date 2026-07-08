"""tools_augmented.py
--------------------------------
High-level abstractions ("tools") that an autonomous agent can call in
order to navigate the *augmented* synthetic_finance.db.  The toolbox is
purposefully split into multiple small, composable helpers so that a
solution requires more than a single hop (document ➜ note ➜ metric ➜
calculation).

Only read-only access to the SQLite database is exposed.  The underlying
schema is described in `synthetic_db_generator_augmented.py`.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
#                           INTERNAL DB CONNECTION
# ---------------------------------------------------------------------------

def _get_ro_connection():
    """Return a *read-only* SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                               CORE TOOLS
# ---------------------------------------------------------------------------

def list_disclosure_document_ids(year: int, doc_type: Optional[str] = None) -> List[int]:
    """Return IDs of disclosure_documents for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g. 2009).
    doc_type : str | None, optional
        If provided, filter on document type (e.g. "10-K").

    Returns
    -------
    List[int]
        Document IDs (may be empty if no matching document exists).
    """
    query = "SELECT document_id FROM disclosure_documents WHERE fiscal_year = ?"
    params = [year]
    if doc_type:
        query += " AND doc_type = ?"
        params.append(doc_type)

    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(query + " ORDER BY document_id;", params)
        return [int(row[0]) for row in cur.fetchall()]


def get_inventory_note_ids(document_id: int) -> List[int]:
    """Return inventory note IDs associated with the given disclosure document."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT note_id
            FROM inventory_notes
            WHERE document_id = ? AND note_section = 'inventory_costs'
            ORDER BY note_id;
            """,
            (document_id,),
        )
        return [int(row[0]) for row in cur.fetchall()]


def list_metrics_in_note(note_id: int) -> List[str]:
    """List all distinct metric names disclosed within a note."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT DISTINCT metric_name FROM inventory_metrics WHERE note_id = ? ORDER BY metric_name;",
            (note_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_metric_amount(note_id: int, metric_name: str) -> float:
    """Fetch the *amount* (in millions of USD) for a particular metric inside the given note."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM inventory_metrics
            WHERE note_id = ? AND metric_name = ?
            LIMIT 1;
            """,
            (note_id, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found in note_id {note_id}.")
        return float(row[0])


def calculate_percentage_change(new_value: float, old_value: float) -> str:
    """Utility helper – compute percentage change and format as an integer percent string."""
    if old_value == 0:
        raise ZeroDivisionError("old_value is zero; cannot compute percentage change.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{int(round(pct))}%"


# ---------------------------------------------------------------------------
#                           DISTRACTOR / AUX TOOLS
# ---------------------------------------------------------------------------

def list_all_metric_names() -> List[str]:
    """Return a sorted list of *all* distinct metric names in the DB (mostly a distraction)."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT metric_name FROM inventory_metrics ORDER BY metric_name;")
        return [row[0] for row in cur.fetchall()]


def get_commodity_cost_estimate(year: int, commodity: str) -> Optional[float]:
    """Return the estimated cost increase for a commodity in a given year (not needed for the task)."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT estimated_increase_pct
            FROM commodity_cost_estimates
            WHERE fiscal_year = ? AND commodity = ?
            LIMIT 1;
            """,
            (year, commodity),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


# ---------------------------------------------------------------------------
#                     CONVENIENCE (SINGLE-HOP) WRAPPER
# ---------------------------------------------------------------------------

def get_excess_current_over_lifo(year: int) -> float:
    """High-level shortcut that stitches together the low-level tools above.

    Steps
    -----
    1. Fetch the first 10-K document for the year.
    2. Locate the related inventory note.
    3. Extract the metric amount for "excess_current_over_lifo".

    Returns
    -------
    float
        Amount in millions of USD.
    """
    doc_ids = list_disclosure_document_ids(year, doc_type="10-K")
    if not doc_ids:
        raise ValueError(f"No 10-K document found for fiscal year {year}.")

    # Take the first matching document (deterministic because ORDER BY in list_disclosure_document_ids)
    note_ids = get_inventory_note_ids(doc_ids[0])
    if not note_ids:
        raise ValueError(f"No inventory note linked to document {doc_ids[0]} (year {year}).")

    # Again, deterministic choice – take the first note.
    return get_metric_amount(note_ids[0], "excess_current_over_lifo")
