import sqlite3
from typing import Dict, List, Tuple, Any

DB_PATH = "synthetic_finance.db"  # Default DB path produced by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH):
    """Return a sqlite connection (caller must close)."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _component_id_by_name(component_name: str, conn: sqlite3.Connection) -> int:
    cur = conn.cursor()
    cur.execute("SELECT component_id FROM components WHERE name = ?;", (component_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Component '{component_name}' does not exist in DB")
    return int(row[0])


# ---------------------------------------------------------------------------
# Public tools – these are exposed to the agent
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of fiscal years for which ANY tax benefit data exists."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM tax_benefit_values;")
        years = sorted([int(r[0]) for r in cur.fetchall()])
        return years
    finally:
        conn.close()


def list_components() -> List[str]:
    """Return the list of component names tracked in the database."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM components ORDER BY name;")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_component_value(year: int, component_name: str) -> float:
    """Retrieve a single numeric value for a given year and component.

    Parameters
    ----------
    year : int
        Fiscal year of interest.
    component_name : str
        The component to fetch (e.g., "ending_balance").

    Returns
    -------
    float
        The stored numeric value.
    """
    conn = _get_connection()
    try:
        comp_id = _component_id_by_name(component_name, conn)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM tax_benefit_values
            WHERE year = ? AND component_id = ?;
            """,
            (year, comp_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No value recorded for year {year} and component '{component_name}'")
        return float(row[0])
    finally:
        conn.close()


def compute_difference(a: float, b: float) -> float:
    """Return the arithmetic difference a - b."""
    return a - b


def get_economic_indicators(year: int) -> Dict[str, Any]:
    """Fetch unrelated macro-economic indicators for a given year (distraction)."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT gdp_growth, inflation, unemployment_rate FROM economic_indicators WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No economic data for year {year}")
        return {
            "gdp_growth": row[0],
            "inflation": row[1],
            "unemployment_rate": row[2],
        }
    finally:
        conn.close()
