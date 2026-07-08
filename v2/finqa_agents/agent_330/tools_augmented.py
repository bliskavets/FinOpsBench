"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
A richer toolkit intended for use with the *augmented* synthetic_finance.db that
was produced by `synthetic_db_generator_augmented.py`.

Design philosophy
-----------------
1.  Keep low-level data access granular so that an agent needs several calls to
    obtain the final answer (multi-hop reasoning).
2.  Provide a couple of helper / arithmetic tools so the agent does not have to
    perform the calculations in natural language – yet it still has to decide
    **which** tools to chain.
3.  Add a few plausible-looking decoy tools exposing the `tax_adjustments`
    table.  They are *not* required for the correct solution but can mislead a
    poorly-reasoned agent.

All tools have simple signatures composed of JSON-serialisable arguments so that
LLM frameworks that rely on structured tool calling (like `smolagents`) can use
them out-of-the-box.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Dict, Union

# ----------------------------------------------------------------------------
#  Internal helpers (not exposed as tools)
# ----------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic database."""
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# =============================================================================
#  Primary data-retrieval tools (tax_components)
# =============================================================================

def fetch_tax_component_value(year: int, component: str) -> float:  # noqa: N802
    """Return the percentage value of *component* for the given *year*.

    Example
    -------
    ```python
    >>> fetch_tax_component_value(2003, "statutory")
    35.0
    ```
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT pct_value
        FROM   tax_components
        WHERE  year = ? AND component = ?
        """,
        (year, component),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No tax-component value found for year={year}, component='{component}'.")
    return float(row[0])


def list_tax_components(year: int) -> Dict[str, float]:  # noqa: N802
    """Return a mapping {component: pct_value, ...} for the given *year*."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT component, pct_value
        FROM   tax_components
        WHERE  year = ?
        """,
        (year,),
    )
    rows = cur.fetchall()
    conn.close()
    return {comp: float(val) for comp, val in rows}


# =============================================================================
#  Calculation helpers
# =============================================================================

def calculate_sum(values: List[Union[int, float]]) -> float:  # noqa: N802
    """Return the arithmetic sum of *values* (percentage points)."""
    return float(sum(values))


def calculate_difference(current: Union[int, float], previous: Union[int, float]) -> float:  # noqa: N802
    """Return *current − previous* so a negative result means a decrease."""
    return float(current) - float(previous)


def format_percentage(value: float, decimals: int = 1) -> str:  # noqa: N802
    """Return *value* formatted like "-5.5%" with the chosen precision."""
    text = f"{value:.{decimals}f}%"
    if text.startswith("+"):
        text = text[1:]
    return text


# =============================================================================
#  Decoy tools over `tax_adjustments` (not necessary for the task)             
# =============================================================================

def fetch_tax_adjustment_impact(year: int, adj_code: str) -> float:  # noqa: N802
    """Return the individual *pct_impact* of a specific tax adjustment.

    Notes
    -----
    This information is **irrelevant** for computing the total effective tax
    rate because the `tax_components` table already includes all impacts.  It
    exists solely to increase the search space for the agent.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT pct_impact
        FROM   tax_adjustments
        WHERE  year = ? AND adj_code = ?
        """,
        (year, adj_code),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No adjustment found for year={year}, code='{adj_code}'.")
    return float(row[0])


def list_tax_adjustments(year: int) -> List[Dict[str, Union[str, float]]]:  # noqa: N802
    """Return a list of all tax-adjustment records for *year* (decoy)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT adj_code, description, pct_impact
        FROM   tax_adjustments
        WHERE  year = ?
        ORDER BY adj_code
        """,
        (year,),
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {"adj_code": code, "description": desc, "pct_impact": float(impact)}
        for code, desc, impact in rows
    ]


# Public export list for easier introspection
__all__ = [
    # Core retrieval
    "fetch_tax_component_value",
    "list_tax_components",
    # Math helpers
    "calculate_sum",
    "calculate_difference",
    "format_percentage",
    # Decoys
    "fetch_tax_adjustment_impact",
    "list_tax_adjustments",
]
