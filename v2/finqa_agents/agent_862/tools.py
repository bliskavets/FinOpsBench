"""Collection of high-level tools that an agent can use to retrieve
specific information from the synthetic finance database.  The tools are
intentionally narrow in scope so that an agent must combine several of
them (multiple hops) to arrive at the final answer.

Every tool hides raw SQL access – the agent can only obtain information
exposed via these helper functions.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent) --------------------------------
# ---------------------------------------------------------------------------

_DB_FILENAME = "synthetic_finance.db"


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database.

    Parameters
    ----------
    db_path : str | None
        Path to the database file.  If *None*, the default
        "synthetic_finance.db" in the current working directory is used.
    """

    path = Path(db_path or _DB_FILENAME)
    if not path.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at: {path.resolve()}"
        )
    # Use URI with immutable=1 to ensure read-only access.
    return sqlite3.connect(f"file:{path}?immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Tools exposed to the agent -------------------------------------------------
# ---------------------------------------------------------------------------

def get_available_years_for_nonvested_incentive_shares() -> List[int]:
    """Return the list of distinct fiscal years for which the database
    contains information about *non-vested incentive/performance unit
    shares*.

    The years are returned in ascending order.
    """
    conn = _get_connection()
    try:
        cursor = conn.execute(
            """
            SELECT DISTINCT year
            FROM nonvested_shares
            WHERE share_type = 'incentive_performance_unit'
            ORDER BY year ASC;
            """
        )
        return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


def get_nonvested_incentive_shares_for_year(year: int) -> int:
    """Return the *shares in thousands* outstanding at *year-end* for
    *non-vested incentive/performance unit* grants corresponding to the
    specified *year*.

    If the year is not present, the function raises a *ValueError*.
    """
    conn = _get_connection()
    try:
        cursor = conn.execute(
            """
            SELECT shares_in_thousands
            FROM nonvested_shares
            WHERE year = ? AND share_type = 'incentive_performance_unit';
            """,
            (year,),
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(
                f"No non-vested incentive/performance share data for year {year}"
            )
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Additional, potentially distracting tools ----------------------------------
# ---------------------------------------------------------------------------

def get_total_intrinsic_value_of_options_exercised(year: int) -> int:
    """Return the total *intrinsic value* (in millions of USD) of stock
    options exercised in the supplied *year*.

    NOTE: This information is unrelated to the question at hand but is
    provided to emulate a realistic toolset with both relevant and
    irrelevant tools.
    """
    conn = _get_connection()
    try:
        cursor = conn.execute(
            """
            SELECT intrinsic_value_mil
            FROM option_intrinsic_values
            WHERE year = ?;
            """,
            (year,),
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(
                f"No intrinsic value information available for year {year}"
            )
        return row[0]
    finally:
        conn.close()

# End of tools.py