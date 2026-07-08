"""tools.py

A small collection of domain-specific helper functions ("tools") that an
agent can invoke to reason about regulatory-capital figures stored in the
synthetic SQLite database generated in the previous step.

Each public function is intended to be callable by name from an agentic
framework (e.g. a ToolCallingAgent).  The docstrings are therefore written in
plain language and clearly describe each tool’s purpose, inputs, and output.

The database file defaults to ``synthetic_finance.db`` but the location can be
customised through the ``FINANCE_DB_PATH`` environment variable so that test
harnesses can point to temporary copies.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _db_path() -> Path:
    """Return the path to the SQLite database containing the finance data."""
    return Path(os.environ.get("FINANCE_DB_PATH", "synthetic_finance.db")).resolve()


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Run a parameterised SELECT that must return at most one numeric cell."""
    db_file = _db_path()
    if not db_file.exists():
        raise FileNotFoundError(
            f"Expected database at {_db_path()}, but file does not exist. "
            "Have you run synthetic_db_generator.py?"
        )

    with closing(sqlite3.connect(db_file)) as conn, conn, closing(conn.cursor()) as cur:
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public agent-callable tools
# ---------------------------------------------------------------------------

def get_capital_value(metric: str, year: int) -> float:
    """Return the value (in millions of USD) for a specific capital metric.

    Parameters
    ----------
    metric : str
        The name of the capital metric, e.g. "tier_1_capital" or
        "total_capital".
    year : int
        The calendar year of interest (e.g. 2013).

    Returns
    -------
    float
        The amount in millions of USD.  If the metric/year pair does not exist
        in the database, the function raises a ``ValueError``.
    """
    value = _fetch_single_value(
        "SELECT value_millions FROM capital WHERE metric = ? AND year = ?;",
        (metric, year),
    )
    if value is None:
        raise ValueError(f"No data for metric '{metric}' in year {year}.")
    return float(value)


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* ➜ *new_value*.

    The result is expressed as a positive number when *new_value* > *old_value*
    and negative otherwise.

    Example
    -------
    >>> calculate_percentage_change(100, 108)
    8.0
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    return (new_value - old_value) / old_value * 100.0