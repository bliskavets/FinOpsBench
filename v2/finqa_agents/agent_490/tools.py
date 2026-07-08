"""tools.py

A collection of domain-specific helper functions ("tools") that an agent can
use to retrieve data from the synthetic finance database and perform the
multi-step calculations needed to answer questions about outstanding surety
bonds.

Each public function is intended to be exposed to a tool-calling agent.  The
function names and docstrings are therefore written so that they can be
understood without reading the underlying code.  No function provides raw SQL
access; instead, the helper functions expose narrowly-scoped, semantically
meaningful operations.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _get_db_path() -> str:
    """Return the path to the SQLite database.

    The agent runner may set the environment variable ``SYNTHETIC_DB_PATH`` to
    override the default file name ("synthetic_finance.db").  This makes the
    tools more flexible when used in different sandboxes.
    """

    return os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Run *query* against the database and return the first column of the first
    row (or ``None`` if the query returns no rows).
    """

    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row is not None else None

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_outstanding_surety_bonds(year: int) -> float:  # noqa: D401 – imperative verb preferred
    """Return the dollar amount (in millions) of outstanding surety bonds for *year*.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2010 or 2009).

    Returns
    -------
    float
        Outstanding surety bond amount expressed in *USD millions*.

    Usage example (for an agent):
    >>> amt_2010 = get_outstanding_surety_bonds(2010)
    """

    value = _fetch_single_value(
        "SELECT outstanding_amount FROM surety_bonds WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No outstanding surety-bond record found for year {year}.")
    return float(value)


def round_down_to_nearest_50(amount: float) -> float:  # noqa: D401
    """Round *amount* (in millions) **down** to the nearest 50-million increment.

    This mirrors management's convention of discussing changes in $50-million
    bands (as observed in the source disclosure).  The function is provided as
    a separate tool so that an agent must compose multiple steps to obtain the
    final answer, rather than receiving the ratio directly.
    """

    return (amount // 50.0) * 50.0


def calculate_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:  # noqa: D401
    """Return *numerator* divided by *denominator*, rounded to the specified precision.

    An agent can supply the 2010 amount as the numerator and the
    *rounded* 2009 amount as the denominator to obtain the year-over-year
    ratio requested in the question.
    """

    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a ratio.")
    return round(numerator / denominator, decimals)
