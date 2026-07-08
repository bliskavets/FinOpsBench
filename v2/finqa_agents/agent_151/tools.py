"""
Financial guarantee helper tools for language-model agents
---------------------------------------------------------
These tools provide a *safe* abstraction layer over the underlying
`synthetic_finance.db` SQLite database so that an agent can retrieve the
figures it needs *without* executing arbitrary SQL.  Each tool encapsulates
one well-defined action described in its docstring.  The set is intentionally
kept small and composable so the agent must chain several calls together to
arrive at the final answer.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# Default location of the synthetic DB (created by synthetic_db_generator.py)
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed as tools)
###############################################################################

def _get_connection(db_path: Path | str = _DB_PATH) -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection to the finance DB."""

    # SQLite URI opening with immutable=1 makes the DB read-only which is a
    # sensible default for our tools.
    uri = f"file:{Path(db_path).resolve()}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# Public tool functions
###############################################################################


def list_available_guarantee_types() -> List[str]:
    """Return every unique `guarantee_type` present in the database."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT DISTINCT guarantee_type FROM guarantee_balances ORDER BY guarantee_type"
        )
        return [row[0] for row in cur.fetchall()]


def get_balance_for_guarantee(guarantee_type: str, year: int) -> float:
    """Return the reported balance (in millions) for a particular guarantee type and year.

    Example usage (Python):
        >>> get_balance_for_guarantee("stable value protection", 2013)
        24906.0
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM guarantee_balances
            WHERE guarantee_type = ? AND year = ?
            """,
            (guarantee_type, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No balance found for guarantee_type='{guarantee_type}', year={year}."
            )
        return float(row[0])


def compute_percentage_change(new_value: float, old_value: float, *, precision: int = 1) -> str:
    """Return the percentage change from *old_value* to *new_value* as a formatted string.

    Formula: ((new - old) / old) * 100

    The result is rounded to `precision` decimal places and a trailing '%' sign
    is appended so that the agent can directly quote the answer.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; percentage change undefined.")
    pct = ((new_value - old_value) / old_value) * 100.0
    formatted = f"{round(pct, precision):.{precision}f}%"
    return formatted


###############################################################################
# Simple self-test when the module is executed directly
###############################################################################

if __name__ == "__main__":  # pragma: no cover
    # Quick sanity check that the default DB exists and the tools work.
    assert _DB_PATH.exists(), (
        "synthetic_finance.db not found.  Run synthetic_db_generator.py first."
    )

    types = list_available_guarantee_types()
    print("Guarantee types:", types)

    amt_2013 = get_balance_for_guarantee("stable value protection", 2013)
    amt_2012 = get_balance_for_guarantee("stable value protection", 2012)
    print("Balances (2013, 2012):", amt_2013, amt_2012)

    print("Computed % change:", compute_percentage_change(amt_2013, amt_2012))