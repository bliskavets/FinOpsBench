"""tools.py – Abstractions that expose just enough information for an agent
   to answer questions about Goldman Sachs’ lending commitments.

Each tool is a thin wrapper **around** the underlying SQLite database created by
`synthetic_db_generator.py`.  Direct SQL access is intentionally hidden so that
agents must reason about which tool(s) to invoke and in what order.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Optional

# Path to the SQLite DB.  It can be overridden via the FINANCE_DB_PATH env var so
# that unit-tests can point to a temporary location.
DB_PATH: str = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Helper (internal) – open the DB in read-only mode for safety.
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection to the finance DB."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools – these are the only functions the agent will see.
# ---------------------------------------------------------------------------

def get_lending_commitment_amount(category: str, year: int) -> int:  # noqa: D401
    """Return the balance (in USD millions) for a given lending-commitment
    category and reporting year.

    Example usage:
        >>> get_lending_commitment_amount("held for investment", 2018)
        120997
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount_millions
              FROM lending_commitments
             WHERE lower(category) = lower(?)
               AND reporting_year   = ?
            """,
            (category, year),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"No record found for category '{category}' in year {year}."  # pragma: no cover
        )
    return int(row[0])


def compute_growth_rate(current_amount: int, previous_amount: int, decimals: int = 1) -> str:  # noqa: D401
    """Compute the percentage change from *previous_amount* to *current_amount*.

    The result is rounded to *decimals* decimal places and returned as a string
    with a trailing percent sign (e.g., "-2.8%") so that agents can directly
    cite it in their answers.
    """
    if previous_amount == 0:
        raise ZeroDivisionError("previous_amount cannot be zero when computing growth rate")  # pragma: no cover

    rate = (current_amount - previous_amount) / previous_amount * 100.0
    rounded = round(rate, decimals)
    # Convert -0.0 to 0.0 for cleanliness.
    if rounded == 0:
        rounded = abs(rounded)
    return f"{rounded}%"