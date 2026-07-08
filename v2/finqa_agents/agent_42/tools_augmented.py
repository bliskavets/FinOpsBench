import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

"""tools_augmented.py

A richer, more granular set of helper utilities that sit **on top of** the
SQLite database produced by `synthetic_db_generator_augmented.py`.

The schema of that database is reproduced here for reference (but *not* for
agents):

    companies(company_id INTEGER PK, name TEXT)
    revenue_components(component_id INTEGER PK, name TEXT, category TEXT)
    component_revenue(company_id, component_id, year, revenue_mm REAL)
    year_total_revenue(company_id, year, total_revenue_mm REAL)

The objective for an agent is to combine the atomic facts exposed by these
helpers in order to compute derived metrics such as revenue shares.

Notes for tool authors
----------------------
* Direct SQL access is **not** exposed.  Each function implements one narrowly
  scoped query.
* All numeric amounts are expressed in **millions of U.S. dollars** to stay
  consistent with the scenario description.
* A deliberately oversized toolbox is provided: only a subset is required to
  solve the target question, the rest exists to add plausible distraction.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internals – generic helpers not meant to be used by the agent directly
# ---------------------------------------------------------------------------

def _ensure_db_exists() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' is missing. Generate it via "
            "synthetic_db_generator_augmented.py before using the tools."
        )


def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Run *query* expecting a **single** row result. Returns None if no row."""
    _ensure_db_exists()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    _ensure_db_exists()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools – accessible to the agent
# ---------------------------------------------------------------------------

# --- Entity look-ups --------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """Return the primary-key identifier of *company_name* (case-insensitive)."""
    row = _fetch_one(
        "SELECT company_id FROM companies WHERE LOWER(name) = LOWER(?)", (company_name,)
    )
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in the database.")
    return row[0]


def list_company_names() -> List[str]:
    """Return a list of all company names present in the database."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY name")
    return [r[0] for r in rows]


def get_component_id(component_name: str) -> int:
    """Return the identifier for the given revenue component (exact match)."""
    row = _fetch_one(
        "SELECT component_id FROM revenue_components WHERE name = ?", (component_name,)
    )
    if row is None:
        raise ValueError(f"Component '{component_name}' not found in the database.")
    return row[0]


def list_revenue_components(category: Optional[str] = None) -> List[str]:
    """List all component names, optionally filtered by *category*."""
    if category is None:
        rows = _fetch_all("SELECT name FROM revenue_components ORDER BY name")
    else:
        rows = _fetch_all(
            "SELECT name FROM revenue_components WHERE category = ? ORDER BY name",
            (category,),
        )
    return [r[0] for r in rows]

# --- Financial metrics ------------------------------------------------------

def get_component_revenue(company_id: int, component_id: int, year: int) -> float:
    """Return revenue (in millions) for *component_id* of *company_id* in *year*."""
    row = _fetch_one(
        """
        SELECT revenue_mm
        FROM component_revenue
        WHERE company_id = ? AND component_id = ? AND year = ?
        """,
        (company_id, component_id, year),
    )
    if row is None:
        raise ValueError(
            f"Revenue for company_id={company_id}, component_id={component_id}, year={year} not found."
        )
    return row[0]


def get_total_revenue(company_id: int, year: int) -> float:
    """Return the *total* firm revenue for *company_id* and *year*."""
    row = _fetch_one(
        "SELECT total_revenue_mm FROM year_total_revenue WHERE company_id = ? AND year = ?",
        (company_id, year),
    )
    if row is None:
        raise ValueError(
            f"Total revenue for company_id={company_id}, year={year} not found."
        )
    return row[0]


def get_category_revenues(company_id: int, category: str, year: int) -> Dict[str, float]:
    """Return a mapping {component_name: revenue} for all components in *category*."""
    rows = _fetch_all(
        """
        SELECT rc.name, cr.revenue_mm
        FROM component_revenue AS cr
        JOIN revenue_components AS rc USING(component_id)
        WHERE cr.company_id = ? AND cr.year = ? AND rc.category = ?
        """,
        (company_id, year, category),
    )
    return {name: rev for name, rev in rows}

# --- Formatting helpers -----------------------------------------------------

def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return `part / whole * 100` as a percentage string with fixed decimals."""
    if whole == 0:
        raise ZeroDivisionError("The 'whole' value must not be zero.")
    pct = round(part / whole * 100, decimals)
    return f"{pct:.{decimals}f}%"

# --- Distractor utilities (not required for the solution) -------------------

def get_average_component_revenue(company_id: int, component_id: int, start_year: int, end_year: int) -> float:
    """Average annual revenue for a component across a year span (inclusive)."""
    if start_year > end_year:
        raise ValueError("start_year must be <= end_year")
    row = _fetch_one(
        """
        SELECT AVG(revenue_mm)
        FROM component_revenue
        WHERE company_id = ? AND component_id = ? AND year BETWEEN ? AND ?
        """,
        (company_id, component_id, start_year, end_year),
    )
    return 0.0 if row is None or row[0] is None else row[0]


def get_random_financial_fact(company_id: int) -> str:
    """Return a purely decorative financial factoid (for agent distraction)."""
    name_row = _fetch_one("SELECT name FROM companies WHERE company_id = ?", (company_id,))
    company_name = name_row[0] if name_row else "Unknown Co."
    return (
        f"Did you know? In 2003, {company_name} reported its first ever virtual conference on risk management!"
    )