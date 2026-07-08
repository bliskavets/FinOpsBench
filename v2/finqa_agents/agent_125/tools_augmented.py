"""tools_augmented.py
================================================
A richer collection of *domain-specific* helpers for interrogating
our (augmented) synthetic finance database.  These helpers are
exposed to an LLM agent as discrete **tools**.

Guiding principles when designing these tools:
1. No direct SQL access for the agent – only high-level abstractions.
2. Each tool performs a *single* coherent action, encouraging the
   agent to chain multiple calls (multi-hop reasoning).
3. A few extra/decoy utilities are provided to enlarge the action
   space and make the environment less trivial.

The database schema (see `synthetic_db_generator_augmented.py`) is:
    oci_components(id PK, name)
    oci_balances(component_id FK, year, balance)
    oci_changes(component_id FK, year, change)

Every monetary figure is expressed in **millions of USD**.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by the generator

# ---------------------------------------------------------------------------
# Low-level internal helper
# ---------------------------------------------------------------------------

def _fetchone(query: str, params: tuple = ()) -> Optional[Tuple]:
    """Internal helper that executes a SELECT and returns the first row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def find_component_id(component_name: str) -> int:
    """
    Retrieve the *numeric* identifier of an OCI component given its name.

    Parameters
    ----------
    component_name : str
        The textual name as it appears in financial statements –
        e.g. "accumulated other comprehensive income" (case-insensitive).

    Returns
    -------
    int
        The primary-key `id` of the component inside table `oci_components`.
    """
    row = _fetchone(
        "SELECT id FROM oci_components WHERE LOWER(name) = LOWER(?)", (component_name,)
    )
    if row is None:
        raise ValueError(f"Component '{component_name}' not found in OCI registry.")
    return int(row[0])


def get_year_end_balance(component_id: int, year: int) -> float:
    """
    Fetch the *year-end* balance (31-December) for a given component and year.

    Makes no assumption on which years exist – if the record is missing an
    exception is raised.
    """
    row = _fetchone(
        """
        SELECT balance FROM oci_balances
        WHERE component_id = ? AND year = ?
        """,
        (component_id, year),
    )
    if row is None:
        raise ValueError(f"Balance not found for component id {component_id} in year {year}.")
    return float(row[0])


def get_oci_change(component_id: int, year: int) -> float:
    """
    Return the amount of OCI (Other Comprehensive Income) recognised *during*
    a specified year for a component.
    """
    row = _fetchone(
        "SELECT change FROM oci_changes WHERE component_id = ? AND year = ?",
        (component_id, year),
    )
    if row is None:
        raise ValueError(f"OCI change not found for component id {component_id} in year {year}.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Additional (mostly distracting) tools – may mislead a naïve agent
# ---------------------------------------------------------------------------

def list_all_component_names() -> List[str]:
    """Return an alphabetical list with the full names of every OCI component."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM oci_components ORDER BY name COLLATE NOCASE")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_average_balance_for_year(year: int) -> float:
    """
    Compute the *average* balance across all components for a given year.
    This is provided as a decoy statistic that is **not** needed to answer
    the question but might look enticing to an over-eager agent.
    """
    row = _fetchone(
        "SELECT AVG(balance) FROM oci_balances WHERE year = ?", (year,)
    )
    if row is None or row[0] is None:
        raise ValueError(f"No balance data available for year {year}.")
    return float(row[0])


def search_components(keyword: str) -> List[str]:
    """
    Return the names of components whose label contains the supplied *keyword*
    (case-insensitive).  Useful for discovery when the exact wording is unknown.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    like_pattern = f"%{keyword.lower()}%"
    cur.execute("SELECT name FROM oci_components WHERE LOWER(name) LIKE ?", (like_pattern,))
    results = [row[0] for row in cur.fetchall()]
    conn.close()
    return results
