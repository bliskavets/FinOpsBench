"""
Extended set of tools that operate on the *augmented* synthetic finance
SQLite database (`synthetic_finance.db`).  The schema (see
`synthetic_db_generator_augmented.py`) purposely scatters the information
required to answer the task across several related tables and mixes it with
plenty of irrelevant rows.

The tools below are split such that an agent has to make **multiple hops** in
order to compute the final answer.  Some helper / convenience tools are also
included; a few of them are red-herrings that are *not* needed for the correct
solution but could distract less-robust agents.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# ───────────────────────────  LOW-LEVEL HELPERS  ──────────────────────────── #
###############################################################################

def _open_conn() -> sqlite3.Connection:  # pragma: no cover
    """Open a read-only connection to the SQLite DB (foreign keys ON)."""
    conn = sqlite3.connect(_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

###############################################################################
# ──────────────────────────────  MAIN  TOOLS  ────────────────────────────── #
###############################################################################

def resolve_year_for_query(year_input: int) -> int:
    """Resolve a possibly mistyped year into a valid *calendar* year present
    in the DB.

    The original question says "2107" which is a clear typo for 2017.  This
    helper normalises such input.  The logic is very narrow on purpose – it is
    **not** a generic fuzzy matcher.

    Parameters
    ----------
    year_input : int
        Year value as read from the user / question.

    Returns
    -------
    int
        Canonical calendar year that should be looked-up in the database.
    """
    if year_input == 2107:
        return 2017
    return year_input


def get_year_id(calendar_year: int) -> int:
    """Translate a calendar year (e.g., 2017) into the internal *Years.id*.

    Raises a ValueError if the year is missing from the DB.
    """
    conn = _open_conn()
    cur = conn.execute("SELECT id FROM Years WHERE calendar_year = ?;", (calendar_year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year {calendar_year} is not present in the database.")
    return row[0]


def list_obligation_types() -> List[str]:
    """Return all obligation-type names present in the DB (purely informational)."""
    conn = _open_conn()
    rows = conn.execute("SELECT name FROM ObligationTypes;").fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_obligation_header_id(year_id: int, obligation_type_name: str) -> int:
    """Retrieve *ObligationsHeader.id* for the given year/type combo.

    An obligation-type name mismatch or absence of the pair yields ValueError.
    """
    conn = _open_conn()
    cur = conn.execute(
        """
        SELECT oh.id
        FROM   ObligationsHeader AS oh
        JOIN   ObligationTypes  AS ot  ON ot.id  = oh.type_id
        WHERE  oh.year_id = ? AND ot.name = ?;
        """,
        (year_id, obligation_type_name),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No obligation header for year-id {year_id} & type '{obligation_type_name}'.")
    return row[0]


def get_breakdown_components(header_id: int, desired_components: Tuple[str, ...] | None = None) -> Dict[str, float]:
    """Fetch component amounts (in millions) for a given obligations *header*.

    Parameters
    ----------
    header_id : int
        ID from *ObligationsHeader* table.
    desired_components : tuple[str] | None
        If provided, filter the returned mapping to just these component_type
        values.  Case-sensitive.

    Returns
    -------
    dict[str, float]
        Mapping from component_type → amount_million.
    """
    conn = _open_conn()
    cur = conn.execute(
        """
        SELECT component_type, amount_million
        FROM   ObligationBreakdown
        WHERE  header_id = ?;
        """,
        (header_id,),
    )
    rows = cur.fetchall()
    conn.close()

    if not rows:
        raise ValueError(f"No breakdown rows for header-id {header_id}.")

    components = {comp: amt for comp, amt in rows}
    if desired_components is not None:
        components = {k: v for k, v in components.items() if k in desired_components}
    return components


def sum_amounts(amounts: List[float]) -> float:
    """Return *rounded* sum of the provided floating-point amounts (2 d.p.)."""
    if not amounts:
        raise ValueError("No amounts were supplied for summation.")
    return round(sum(float(x) for x in amounts), 2)

###############################################################################
# ───────────────────────────  DISTRACTOR  TOOLS  ─────────────────────────── #
###############################################################################

def get_operating_lease_total(year: int) -> float:
    """Return the *Operating Lease* total_million for the supplied calendar year.

    This tool is **NOT** needed for the target question but can lure an agent
    into a wrong path because the prompt contains a sizable table of operating
    lease payments.  Usage of this tool will not lead to the correct answer.
    """
    conn = _open_conn()
    cur = conn.execute(
        """
        SELECT oh.total_million
        FROM   ObligationsHeader AS oh
        JOIN   ObligationTypes  AS ot  ON ot.id  = oh.type_id
        JOIN   Years            AS y   ON y.id   = oh.year_id
        WHERE  ot.name = 'Operating Lease' AND y.calendar_year = ?;
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Operating-lease total for year {year} not found.")
    return row[0]


def calculate_percentage(part: float, whole: float) -> float:
    """Utility that returns (part / whole) × 100 rounded to 2 decimals."""
    if whole == 0:
        raise ZeroDivisionError("Whole must be non-zero.")
    return round((part / whole) * 100.0, 2)
