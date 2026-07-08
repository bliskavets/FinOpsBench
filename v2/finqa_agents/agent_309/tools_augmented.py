"""tools_augmented.py

Augmented tool-set that interfaces with the more complex synthetic_finance.db
produced by *synthetic_db_generator_augmented.py*.

Design philosophy
-----------------
The database now stores cash-flow information *by division*.  Therefore an
agent that wishes to obtain the consolidated cash-flow amount for a fiscal
year must:
  1. Discover which divisions are relevant (ideally restricting itself to
     those whose status == 'active').
  2. Retrieve the cash-flow amount for each of those divisions for the
     target year.
  3. Aggregate (sum) across divisions.

Only then can it proceed to calculate multi-year averages etc.

The tools below expose exactly the primitives required for such a workflow
while *also* adding a few distractor utilities that are irrelevant to the
current question but look potentially useful.

All monetary amounts are expressed in **millions of U.S. dollars**.
"""

from typing import List, Dict, Tuple
import sqlite3

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core tools that *can* lead to the correct answer
# ---------------------------------------------------------------------------

def list_fiscal_years() -> List[int]:
    """Return all fiscal years contained in the system, sorted ascending."""
    rows = _fetchall("SELECT year FROM fiscal_year ORDER BY year;")
    return [r[0] for r in rows]


def list_divisions(active_only: bool = True) -> List[str]:
    """Return the names of divisions.

    Parameters
    ----------
    active_only : bool, default True
        If True (default), only divisions whose *status* is 'active' are
        returned.  If False, all divisions are returned regardless of status.
    """
    if active_only:
        rows = _fetchall(
            "SELECT name FROM division WHERE status = 'active' ORDER BY name;"
        )
    else:
        rows = _fetchall("SELECT name FROM division ORDER BY name;")
    return [r[0] for r in rows]


def get_division_status(division_name: str) -> str:
    """Return the status of a particular division (e.g. 'active', 'inactive')."""
    rows = _fetchall(
        "SELECT status FROM division WHERE name = ?;",
        (division_name,),
    )
    if not rows:
        raise ValueError(f"Division '{division_name}' not found in database.")
    return rows[0][0]


def get_cash_flow(year: int, division_name: str) -> float:
    """Return the cash-flow amount (in millions) for a given *division* and *year*."""
    rows = _fetchall(
        """
        SELECT cf.amount_million
        FROM   cash_flow  AS cf
        JOIN   fiscal_year AS fy  ON fy.id = cf.year_id
        JOIN   division    AS d   ON d.id  = cf.division_id
        WHERE  fy.year = ? AND d.name = ?;
        """,
        (year, division_name),
    )
    if not rows:
        raise ValueError(
            f"No cash-flow data for division '{division_name}' in year {year}."
        )
    return rows[0][0]


def aggregate_cash_flow(year: int, include_inactive: bool = False) -> float:
    """Return *total* cash-flow across divisions for a given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year of interest.
    include_inactive : bool, default False
        If False (default) only divisions whose status == 'active' are
        considered.  If True, all divisions contribute to the total.
    """
    if include_inactive:
        status_clause = ""
    else:
        status_clause = "AND d.status = 'active'"
    rows = _fetchall(
        f"""
        SELECT SUM(cf.amount_million)
        FROM   cash_flow  AS cf
        JOIN   fiscal_year AS fy ON fy.id = cf.year_id
        JOIN   division    AS d  ON d.id  = cf.division_id
        WHERE  fy.year = ? {status_clause};
        """,
        (year,),
    )
    total = rows[0][0]
    if total is None:
        raise ValueError(f"No cash-flow data found for year {year}.")
    return float(total)


def compute_average(values: List[float]) -> float:
    """Arithmetic mean of a list of numbers."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(values) / len(values)

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not required for the answer)
# ---------------------------------------------------------------------------

def list_metrics() -> List[str]:
    """Return the names of corporate-level financial metrics available."""
    rows = _fetchall("SELECT name FROM metric ORDER BY name;")
    return [r[0] for r in rows]


def get_metric_value(year: int, metric_name: str) -> float:
    """Retrieve the amount (in millions) for a *metric* in a given year."""
    rows = _fetchall(
        """
        SELECT mv.amount_million
        FROM metric_value AS mv
        JOIN fiscal_year AS fy ON fy.id = mv.year_id
        JOIN metric      AS m  ON m.id  = mv.metric_id
        WHERE fy.year = ? AND m.name = ?;
        """,
        (year, metric_name),
    )
    if not rows:
        raise ValueError(
            f"Metric '{metric_name}' not found for fiscal year {year}."
        )
    return rows[0][0]
