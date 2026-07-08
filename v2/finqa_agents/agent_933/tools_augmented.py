import sqlite3
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Tools built on top of the *augmented* synthetic_finance.db database
# ---------------------------------------------------------------------------
# These helper functions provide read-only access to the relevant information
# about floor-space usage that is stored in the normalised, multi-table, multi-
# year schema created by `synthetic_db_generator_augmented.py`.
#
# None of the tools expose raw SQL or table details – they are intentionally
# high-level abstractions that an agent can chain together in multiple steps
# to arrive at the final answer.
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools – kept module-private)
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a *read-only* SQLite connection.

    The URI trick with `mode=ro` makes the database immutable from the
    perspective of the caller.  When the local SQLite build does not support
    the feature we fall back to a normal connection so that the code remains
    portable.
    """
    try:
        return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(db_path)


def _name_to_segment_id(cur: sqlite3.Cursor, segment_name: str) -> int:
    cur.execute(
        """
        SELECT id FROM segment WHERE lower(name) = lower(?)
        """,
        (segment_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown business segment: {segment_name!r}")
    return row[0]


def _id_to_name_map(cur: sqlite3.Cursor, table: str) -> Dict[int, str]:
    cur.execute(f"SELECT id, name FROM {table}")
    return {row[0]: row[1] for row in cur.fetchall()}


# ---------------------------------------------------------------------------
# Public tools – these are meant to be consumed by the language-model agent
# ---------------------------------------------------------------------------

def list_segments(db_path: str = DEFAULT_DB_PATH) -> List[str]:
    """Return a list of all business-segment names present in the database."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM segment ORDER BY name COLLATE NOCASE")
    return [row[0] for row in cur.fetchall()]


def list_facility_types(db_path: str = DEFAULT_DB_PATH) -> List[str]:
    """Return the set of recognised facility-type categories (e.g. owned)."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM facility_type ORDER BY name COLLATE NOCASE")
    return [row[0] for row in cur.fetchall()]


def get_facility_breakdown(segment_name: str, fiscal_year: int, *, db_path: str = DEFAULT_DB_PATH) -> Dict[str, float]:
    """Return a dict mapping *facility_type* → *square_feet_in_millions* for the
    given business *segment* and *fiscal_year*.
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()

    seg_id = _name_to_segment_id(cur, segment_name)
    facility_id_to_name = _id_to_name_map(cur, "facility_type")

    cur.execute(
        """
        SELECT facility_type_id, square_feet_mil
        FROM segment_floor_space
        WHERE segment_id = ? AND fiscal_year = ?
        """,
        (seg_id, fiscal_year),
    )

    rows = cur.fetchall()
    if not rows:
        raise ValueError(
            f"No floor-space data for segment {segment_name!r} in fiscal year {fiscal_year}."
        )

    # Translate facility_type_id → name
    return {facility_id_to_name[fid]: sqft for fid, sqft in rows}


def get_floor_space_for_segment_year(segment_name: str, fiscal_year: int, *, db_path: str = DEFAULT_DB_PATH) -> float:
    """Return *total* square-feet-in-millions for the specified segment and year.

    Internally this aggregates across all facility types.  Agents may choose to
    call this convenience wrapper **or** build the total themselves via
    `get_facility_breakdown` + `sum_floor_space`.
    """
    breakdown = get_facility_breakdown(segment_name, fiscal_year, db_path=db_path)
    return sum(breakdown.values())


def get_overall_floor_space(fiscal_year: int, *, db_path: str = DEFAULT_DB_PATH) -> float:
    """Return the grand total of floor space (in millions of square feet) across
    *all* business segments for the specified fiscal year."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """SELECT SUM(square_feet_mil) FROM segment_floor_space WHERE fiscal_year = ?""",
        (fiscal_year,),
    )
    (total,) = cur.fetchone()
    return float(total)


def sum_floor_space(values: List[float]) -> float:
    """A trivial helper that simply returns the arithmetic sum of *values*.

    This exists mainly to give agents an explicit tool for an elementary step
    in a multi-hop reasoning chain (e.g., adding owned + leased + gov-owned).
    """
    return float(sum(values))
