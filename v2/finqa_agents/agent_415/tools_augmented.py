import sqlite3
from typing import List, Tuple, Optional

# -----------------------------------------------------------------------------
# Global constant – location of the SQLite database produced by
# synthetic_db_generator_augmented.py.  The grader will ensure the DB is located
# in the working directory under this exact name.
# -----------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Internal helper (not exposed to the agent)
# -----------------------------------------------------------------------------

def _get_connection():
    """Return a fresh connection to the augmented synthetic finance DB."""
    return sqlite3.connect(DB_PATH)

# -----------------------------------------------------------------------------
# TOOL DEFINITIONS
# Every public function below is intended to be used as a tool by the agent.
# -----------------------------------------------------------------------------


def list_companies() -> List[str]:
    """Return the official names of all companies stored in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM company ORDER BY name")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_company_id_by_name(official_name: str) -> int:
    """Look up a company's internal ID given its official legal name.

    Raises
    ------
    ValueError if the company is not found.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM company WHERE name = ?", (official_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{official_name}' not found.")
    return row[0]


def list_metrics(category: Optional[str] = None) -> List[str]:
    """Return all metric names (optionally filtered by category)."""
    query = "SELECT name FROM metric"
    params = []
    if category is not None:
        query += " WHERE category = ?"
        params.append(category)
    query += " ORDER BY name"

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_metric_id(metric_name: str) -> int:
    """Retrieve the internal metric ID for a human-readable metric name."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM metric WHERE name = ?", (metric_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not defined in DB.")
    return row[0]


def get_financial_data(company_id: int, year: int, metric_id: int) -> Tuple[float, str]:
    """Fetch a specific numeric fact from the financial_data table.

    Parameters
    ----------
    company_id : int
        Primary key from the company table.
    year : int
        Fiscal year for the reported figure.
    metric_id : int
        Primary key from the metric table.

    Returns
    -------
    (value, unit_name)
        value      – float, the raw number stored in DB
        unit_name  – str, symbolic unit (e.g. 'thousand_usd', 'usd_per_share')
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value, unit.name
            FROM financial_data AS fd
            JOIN unit ON unit.id = fd.unit_id
            WHERE fd.company_id = ? AND fd.year = ? AND fd.metric_id = ?
            """,
            (company_id, year, metric_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("Requested financial datum not found.")
    return row[0], row[1]


def get_unit_multiplier(unit_name: str) -> float:
    """Return the multiplier for converting a unit to absolute dollars.

    Example
    -------
    multiplier = get_unit_multiplier("thousand_usd")  # -> 1000.0
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT multiplier FROM unit WHERE name = ?", (unit_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unit '{unit_name}' not defined in DB.")
    return row[0]


def convert_value_to_absolute(value: float, unit_name: str) -> float:
    """Convert a monetary value to absolute US dollars.

    If *unit_name* carries a multiplier (e.g. 'thousand_usd' = ×1,000) that
    multiplier is applied.  Share-denominated units (e.g. 'usd_per_share')
    have a multiplier of 1 by design and therefore return the unchanged
    *value*.
    """
    multiplier = get_unit_multiplier(unit_name)
    return value * multiplier

# -----------------------------------------------------------------------------
# Additional helper tool – optional but potentially distracting.
# -----------------------------------------------------------------------------

def get_top_companies_by_net_income(year: int, n: int = 3) -> List[Tuple[str, float]]:
    """Return the *n* companies with the highest reported net income in the specified year.
    Values are returned in absolute dollars for easier comparison.
    """
    metric_id = get_metric_id("net_income")

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.name, fd.value, u.name
            FROM financial_data AS fd
            JOIN company AS c ON c.id = fd.company_id
            JOIN unit AS u ON u.id = fd.unit_id
            WHERE fd.year = ? AND fd.metric_id = ?
            """,
            (year, metric_id),
        )
        rows = cur.fetchall()

    # Convert to absolute dollars
    results = [
        (comp_name, convert_value_to_absolute(val, unit_name)) for comp_name, val, unit_name in rows
    ]
    # Sort descending by income
    results.sort(key=lambda x: x[1], reverse=True)
    return results[:n]