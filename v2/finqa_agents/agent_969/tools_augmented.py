import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location produced by synthetic_db_generator_augmented.py

# -------------------------------------------------
# Internal helper(s)
# -------------------------------------------------

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a *read-only* SQLite connection to the synthetic DB."""
    path = db_path or DB_PATH
    # URI mode with read-only flag (defensive)
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)

# -------------------------------------------------
# Public tool functions exposed to the agent
# -------------------------------------------------

def list_regions() -> List[str]:
    """Return the list of region names present in the database.

    This is mostly a discovery / distractor utility enabling an agent to inspect
    what regions exist.  It is *not* strictly required to solve the task but
    provides environmental realism.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM regions ORDER BY name COLLATE NOCASE")
        return [row[0] for row in cur.fetchall()]


def fetch_region_id(region_name: str) -> int:
    """Return the internal numeric identifier for a given region name."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM regions WHERE lower(name) = lower(?)", (region_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Region {region_name!r} not found in database")
        return int(row[0])


def fetch_reserve_type_id(reserve_type_name: str) -> int:
    """Return the internal numeric identifier for a given reserve-type name."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM reserve_types WHERE lower(name) = lower(?)",
            (reserve_type_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Reserve type {reserve_type_name!r} not found in database"
            )
        return int(row[0])


def fetch_reserve_volume(region_id: int, reserve_type_id: int, year: int) -> float:
    """Retrieve the reserve volume (in MMboe) for the specified keys.

    Parameters
    ----------
    region_id : int
        Primary-key from `regions` table obtained via `fetch_region_id()`.
    reserve_type_id : int
        Primary-key from `reserve_types` obtained via `fetch_reserve_type_id()`.
    year : int
        Calendar year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT volume_mmboe
            FROM reserves
            WHERE region_id = ? AND reserve_type_id = ? AND year = ?
            """,
            (region_id, reserve_type_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No reserve entry for region_id={region_id}, reserve_type_id={reserve_type_id}, year={year}"
            )
        return float(row[0])


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return `part` expressed as a percentage of `whole`, formatted as a string.

    Example
    -------
    >>> calculate_percentage(1, 4, decimals=0)
    '25%'
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage because 'whole' is zero")
    pct = (part / whole) * 100
    return f"{pct:.{decimals}f}%"

# -------------------------------------------------
# Additional *noise* helpers – possible distractions
# -------------------------------------------------

def list_available_years(region_name: Optional[str] = None) -> List[int]:
    """Return distinct years for which reserve data exist.

    If `region_name` is supplied, restrict to that region.
    """
    sql = "SELECT DISTINCT year FROM reserves"
    params: tuple = ()
    if region_name is not None:
        sql += " WHERE region_id = (SELECT id FROM regions WHERE lower(name)=lower(?))"
        params = (region_name,)
    sql += " ORDER BY year"

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return [int(row[0]) for row in cur.fetchall()]


def get_average_reserve_volume(region_name: str, reserve_type_name: str) -> float:
    """Return the arithmetic mean of reserve volumes across all years.

    Mostly a distractor – not needed for the particular question.
    """
    r_id = fetch_region_id(region_name)
    t_id = fetch_reserve_type_id(reserve_type_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(volume_mmboe) FROM reserves
            WHERE region_id = ? AND reserve_type_id = ?
            """,
            (r_id, t_id),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("No data to compute average reserve volume")
        return float(row[0])
