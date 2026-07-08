"""tools_augmented.py – public API that an autonomous agent can call.

Every function declared in this file is considered a *tool*.  The agent is
NOT allowed to execute arbitrary SQL – it must compose the provided tools to
arrive at the answer.

The database itself is produced by `synthetic_db_generator_augmented.py` and
is located in the local working directory under the standard filename
`synthetic_finance.db`.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict

DB_FILE = "synthetic_finance.db"

###############################################################################
# Internal helpers – kept private (do not expose to the agent)
###############################################################################

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run *query* and return *all* fetched rows."""
    conn = sqlite3.connect(DB_FILE)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(query: str, params: tuple = ()):  # -> single scalar value
    conn = sqlite3.connect(DB_FILE)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for the given parameters.")
        return row[0]
    finally:
        conn.close()

###############################################################################
# PUBLIC TOOLS  (listed in an order that roughly follows a discovery workflow)
###############################################################################

def list_available_fiscal_years() -> List[int]:
    """Return all fiscal years for which *any* ARO balance data exist."""
    rows = _fetchall("SELECT DISTINCT year FROM fiscal_year ORDER BY year;")
    return [int(r[0]) for r in rows]


def list_versions_for_year(year: int) -> List[str]:
    """List the available data *versions* (e.g. 'audited', 'prelim') for *year*."""
    rows = _fetchall(
        """
        SELECT DISTINCT version
        FROM   aro_balance AS ab
               JOIN fiscal_year AS fy ON fy.id = ab.fiscal_year_id
        WHERE  fy.year = ?;
        """,
        (year,),
    )
    return [r[0] for r in rows]


def list_reference_points(year: int, version: str) -> List[str]:
    """For the given *year* **and** *version*, return the recorded reference points.

    Example reference points are 'SOY' (start of year) or 'EOY' (end of year).
    """
    rows = _fetchall(
        """
        SELECT DISTINCT reference_code
        FROM   aro_balance AS ab
               JOIN fiscal_year AS fy ON fy.id = ab.fiscal_year_id
        WHERE  fy.year = ? AND lower(ab.version) = lower(?);
        """,
        (year, version),
    )
    return [r[0] for r in rows]


def get_aro_amount(year: int, reference_point: str, version: str) -> float:
    """Return the ARO balance (in millions USD).

    Parameters
    ----------
    year : int
        Fiscal year to look up.
    reference_point : str
        Either 'SOY' or 'EOY'.  Case-insensitive; leading/trailing spaces
        are ignored.
    version : str
        Data version to query (e.g. 'audited', 'prelim').  Case-insensitive.
    """
    reference_point = reference_point.strip().upper()
    version = version.strip().lower()

    val = _fetchone(
        """
        SELECT amount_million
        FROM   aro_balance AS ab
               JOIN fiscal_year AS fy ON fy.id = ab.fiscal_year_id
        WHERE  fy.year = ?
          AND  ab.reference_code = ?
          AND  lower(ab.version) = ?;
        """,
        (year, reference_point, version),
    )
    return float(val)


def get_aro_amounts_for_year(year: int, version: str) -> Dict[str, float]:
    """Return a mapping {reference_point -> amount} for the whole *year*.

    Useful if the agent wants to retrieve SOY and EOY in one go.
    """
    rows = _fetchall(
        """
        SELECT reference_code, amount_million
        FROM   aro_balance AS ab
               JOIN fiscal_year AS fy ON fy.id = ab.fiscal_year_id
        WHERE  fy.year = ? AND lower(ab.version) = lower(?);
        """,
        (year, version),
    )
    return {ref: float(val) for ref, val in rows}


def compute_percentage_change(start_value: float, end_value: float) -> float:
    """Compute the percentage change from *start_value* to *end_value*.
    Formula: (end − start) / start × 100.  A negative result indicates a
    decrease.
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero.")
    return (end_value - start_value) / start_value * 100.0

###############################################################################
# ADDITIONAL (distracting) TOOLS – not required to solve the task
###############################################################################

def list_liability_categories() -> List[str]:
    """Return the names of all *other* liability categories (noise)."""
    rows = _fetchall("SELECT name FROM liability_category ORDER BY name;")
    return [r[0] for r in rows]


def get_other_liability_amount(year: int, category: str, reference_point: str) -> float:
    """Return an arbitrary liability balance (pure distraction).

    This information is *irrelevant* for answering the actual question but may
    look tempting to the model.
    """
    ref = reference_point.strip().upper()
    amount = _fetchone(
        """
        SELECT olb.amount_million
        FROM   other_liability_balance AS olb
               JOIN fiscal_year        AS fy  ON fy.id = olb.fiscal_year_id
               JOIN liability_category AS lc  ON lc.id = olb.liability_category_id
        WHERE  fy.year = ? AND lc.name = ? AND olb.reference_code = ?;
        """,
        (year, category, ref),
    )
    return float(amount)
