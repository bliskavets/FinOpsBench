import sqlite3
from pathlib import Path
from typing import Optional, List

"""
Augmented toolset operating on the richer synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.
All functions below are meant to be callable by an external reasoning agent.
The public surface is deliberately split into several small utilities so that
solving the target question requires *multiple* tool invocations (multi-hop
reasoning).
"""

DB_PATH = Path("synthetic_finance.db")

#############################
# Low-level DB helper       #
#############################

def _get_connection():
    """Return a connection to the local SQLite database (read-only)."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at '{DB_PATH.resolve()}'. Run the synthetic DB "
            "generator first."
        )
    return sqlite3.connect(DB_PATH)

########################################
# Public tools exposed to the agent    #
########################################

# --- COMPANY IDENTIFICATION TOOLS -----------------------------------------

def get_company_id_by_name(name: str) -> Optional[int]:
    """Return the internal company ID that exactly matches *name*.

    Parameters
    ----------
    name : str
        Full legal company name (case-insensitive match).

    Returns
    -------
    Optional[int]
        Numeric company identifier, or ``None`` if not found.
    """
    query = """
        SELECT id FROM companies
        WHERE LOWER(name) = LOWER(?)
    """
    with _get_connection() as conn:
        row = conn.execute(query, (name,)).fetchone()
    return row[0] if row else None


def get_company_id_by_alias(alias: str) -> Optional[int]:
    """Return the company ID that uses *alias* (case-insensitive).

    For example, the alias "Priceline" maps to "The Priceline Group Inc.".
    """
    query = """
        SELECT company_id FROM company_aliases
        WHERE LOWER(alias) = LOWER(?)
    """
    with _get_connection() as conn:
        row = conn.execute(query, (alias,)).fetchone()
    return row[0] if row else None

# --- METRIC RETRIEVAL TOOLS ------------------------------------------------

def list_metric_types_for_company(company_id: int) -> List[str]:
    """Return all metric types available for *company_id* (e.g. stock_index)."""
    query = """
        SELECT DISTINCT metric_type
        FROM performance_metrics
        WHERE company_id = ?
        ORDER BY metric_type
    """
    with _get_connection() as conn:
        rows = conn.execute(query, (company_id,)).fetchall()
    return [r[0] for r in rows]


def get_metric_value(company_id: int, year: int, metric_type: str = "stock_index") -> Optional[float]:
    """Return the *value* of *metric_type* for *company_id* and *year*.

    If no such record exists, ``None`` is returned.
    """
    query = """
        SELECT value
        FROM performance_metrics
        WHERE company_id = ? AND year = ? AND metric_type = ?
    """
    with _get_connection() as conn:
        row = conn.execute(query, (company_id, year, metric_type)).fetchone()
    return row[0] if row else None

# --- CALCULATION TOOLS -----------------------------------------------------

def calculate_percentage_growth(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Return percentage growth from *old_value* to *new_value* as a formatted string.

    Example
    -------
    >>> calculate_percentage_growth(285.37, 319.10)
    '11.8%'
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when calculating growth.")
    growth = (new_value - old_value) / old_value * 100.0
    rounded = round(growth, decimals)
    fmt = "{:." + str(decimals) + "f}%"
    return fmt.format(rounded)

# --- ADDITIONAL / DISTRACTOR TOOLS ----------------------------------------

def list_companies_by_sector(sector: str) -> List[str]:
    """Return company names that belong to *sector* (purely distractor)."""
    query = "SELECT name FROM companies WHERE LOWER(sector) = LOWER(?) ORDER BY name"
    with _get_connection() as conn:
        rows = conn.execute(query, (sector,)).fetchall()
    return [r[0] for r in rows]
