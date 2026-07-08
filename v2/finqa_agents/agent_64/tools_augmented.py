import sqlite3
from typing import List, Optional

# =====================================================
# Internal (private) helpers – NOT visible to the agent
# =====================================================

def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic database."""
    # immutable=1 => read-only, exception raised if file does not exist
    return sqlite3.connect("file:synthetic_finance.db?mode=ro&immutable=1", uri=True)


def _name_to_id(entity_name: str) -> Optional[int]:
    """Resolve *entity_name* to its unique **entity_id** (or *None* if unknown)."""
    conn = _get_connection()
    cur = conn.execute(
        "SELECT entity_id FROM entities WHERE name = ?;",
        (entity_name.lower(),),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ======================================
# PUBLIC TOOLS – visible to the agent
# ======================================

def list_all_entities() -> List[str]:
    """Return the full list of entity names stored in the database (companies, indices, etc.)."""
    conn = _get_connection()
    cur = conn.execute("SELECT name FROM entities ORDER BY name;")
    entities = [row[0] for row in cur.fetchall()]
    conn.close()
    return entities


def list_entities_by_category(category: str) -> List[str]:
    """Return entities that belong to a particular *category* (e.g. "company", "index")."""
    conn = _get_connection()
    cur = conn.execute(
        "SELECT name FROM entities WHERE category = ? ORDER BY name;",
        (category.lower(),),
    )
    out = [row[0] for row in cur.fetchall()]
    conn.close()
    return out


def resolve_entity_id(entity_name: str) -> Optional[int]:
    """Given the human-readable *entity_name* return its numeric identifier.

    Many other tools work with *entity_id* rather than names in order to
    encourage the agent to perform an additional reasoning hop.
    """
    return _name_to_id(entity_name)


def get_fiscal_year_end(year: int) -> str:
    """Return the fiscal year-end date (YYYY-09-30) for a given *year*.

    The augmented database contains a *calendar* table that stores fiscal
    quarter information.  The tool isolates the frequently needed September-30
    year-end that is relevant to the disclosure graph.
    """
    target_date = f"{year}-09-30"
    conn = _get_connection()
    cur = conn.execute(
        "SELECT cal_date FROM calendar WHERE cal_date = ?;",
        (target_date,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        raise ValueError(f"Fiscal year-end for {year} not present in calendar table")
    return row[0]


def get_cumulative_value_by_id(entity_id: int, cal_date: str) -> Optional[float]:
    """Retrieve the cumulative total-return value for *entity_id* on *cal_date*.

    Parameters
    ----------
    entity_id : int
        Numeric identifier obtained via *resolve_entity_id()*.
    cal_date : str
        Calendar date in ISO format (YYYY-MM-DD).
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT cumulative_val
          FROM performance
         WHERE entity_id = ?
           AND cal_date  = ?;
        """,
        (entity_id, cal_date),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Simple arithmetic helpers (do NOT touch the database)
# ---------------------------------------------------------------------------

def calculate_return_percentage(initial_value: float, final_value: float) -> float:
    """Given a starting and ending cumulative value, compute the total return percentage.

    The disclosure normalises the starting value to 100, therefore the
    difference *final − initial* already represents the percentage return.
    """
    if initial_value is None or final_value is None:
        raise ValueError("Both initial and final values must be provided.")
    return final_value - initial_value


def calculate_outperformance(return_a: float, return_b: float) -> float:
    """Return by how many percentage points *return_a* exceeds *return_b*."""
    return return_a - return_b

# ---------------------------------------------------------------------------
# Additional *distractor* helper – useful but not required for correct plan
# ---------------------------------------------------------------------------

def compute_average_cumulative(entity_name: str, start_year: int, end_year: int) -> Optional[float]:
    """Compute the average cumulative value for *entity_name* over a span of fiscal years.

    This tool is *not* necessary to answer the main question but could tempt an
    agent down an irrelevant path, making the environment more challenging.
    """
    eid = resolve_entity_id(entity_name)
    if eid is None:
        return None

    conn = _get_connection()
    placeholder_dates = [f"{yr}-09-30" for yr in range(start_year, end_year + 1)]
    cur = conn.execute(
        f"""
        SELECT AVG(cumulative_val)
          FROM performance
         WHERE entity_id = ?
           AND cal_date IN ({','.join('?'*len(placeholder_dates))});
        """,
        (eid, *placeholder_dates),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None
