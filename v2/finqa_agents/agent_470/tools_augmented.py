import sqlite3
from typing import Dict, List, Tuple

"""
Augmented Toolset for the synthetic finance environment
------------------------------------------------------
These helpers provide **abstracted** access to the augmented SQLite database
produced by ``synthetic_db_generator_augmented.py``.  The objective is to give a
language-model agent building-block functions ("tools") that – when composed –
let it derive answers such as the percent revenue growth for Illumina, Inc.
from 2005 to 2006.  The tools purposely require multi-hop reasoning (segment
break-down ➜ aggregation ➜ arithmetic) rather than exposing the final figure in
one call.
"""

DB_PATH: str = "synthetic_finance.db"  # default location created by generator

# ---------------------------------------------------------------------------
# Internal helper: obtain *read-only* SQLite connection
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Tool 1: Discover which companies are present (exploration aid)
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return an alphabetically-sorted list of company names in the DB."""
    query = "SELECT name FROM companies ORDER BY name;"
    with _get_connection() as conn:
        return [row[0] for row in conn.execute(query).fetchall()]

# ---------------------------------------------------------------------------
# Tool 2: Enumerate fiscal years for which *annual* data exists
# ---------------------------------------------------------------------------

def list_annual_years(company_name: str) -> List[int]:
    """List fiscal years that have an *annual* period for the given company."""
    query = (
        """
        SELECT DISTINCT fp.fiscal_year
        FROM fiscal_periods fp
        JOIN companies c ON c.id = fp.company_id
        WHERE c.name = ? AND fp.period_type = 'Annual'
        ORDER BY fp.fiscal_year;
        """
    )
    with _get_connection() as conn:
        return [row[0] for row in conn.execute(query, (company_name,)).fetchall()]

# ---------------------------------------------------------------------------
# Tool 3: Retrieve the *segment* revenue breakdown for an annual period
# ---------------------------------------------------------------------------

def get_annual_segment_breakdown(company_name: str, fiscal_year: int) -> Dict[str, float]:
    """Return a dict mapping each revenue segment to its value (thousands USD).

    Example return: {"RevenueProduct": 48901, "RevenueService": 24600}
    """
    query = (
        """
        SELECT isi.line_item, isi.value
        FROM income_statement_items AS isi
        JOIN fiscal_periods  fp ON fp.id       = isi.period_id
        JOIN companies       c  ON c.id        = fp.company_id
        WHERE c.name = ?
          AND fp.period_type = 'Annual'
          AND fp.fiscal_year = ?
          AND (isi.line_item = 'RevenueProduct' OR isi.line_item = 'RevenueService');
        """
    )
    with _get_connection() as conn:
        rows = conn.execute(query, (company_name, fiscal_year)).fetchall()
        if not rows:
            raise ValueError(f"Revenue segments for {company_name} in {fiscal_year} not found.")
        return {row[0]: float(row[1]) for row in rows}

# ---------------------------------------------------------------------------
# Tool 4: Utility to sum a collection of numeric values
# ---------------------------------------------------------------------------

def sum_values(values: List[float]) -> float:
    """Return the arithmetic sum (as float) of the provided numeric list."""
    return float(sum(values))

# ---------------------------------------------------------------------------
# Tool 5: Compute percent change – identical semantics to minimal toolset
# ---------------------------------------------------------------------------

def compute_percent_change(new_value: float, old_value: float, precision: int = 1) -> float:
    """Compute ((new − old) / old) × 100, rounded to the desired precision."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent change from zero baseline.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, precision)

# ---------------------------------------------------------------------------
# *** Distractor tool *** – Quarterly revenue for a specific quarter
# (Included to increase search space; *not* required for the correct plan.)
# ---------------------------------------------------------------------------

def get_quarterly_total_revenue(company_name: str, fiscal_year: int, quarter: int) -> float:
    """Return total revenue (product + service) for a particular quarter."""
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("Quarter must be 1–4 inclusive.")
    query = (
        """
        SELECT SUM(isi.value)
        FROM income_statement_items AS isi
        JOIN fiscal_periods  fp ON fp.id  = isi.period_id
        JOIN companies       c  ON c.id   = fp.company_id
        WHERE c.name = ? AND fp.period_type = 'Quarterly'
          AND fp.fiscal_year = ? AND fp.quarter = ?
          AND (isi.line_item = 'RevenueProduct' OR isi.line_item = 'RevenueService');
        """
    )
    with _get_connection() as conn:
        row = conn.execute(query, (company_name, fiscal_year, quarter)).fetchone()
        return 0.0 if row[0] is None else float(row[0])
