"""
Tools for querying the synthetic finance database used in the
containerboard-sales scenario.

Each tool is a thin, human-readable abstraction that can be invoked by an
agent.  Direct / arbitrary SQL access is NOT exposed – every function only
returns the exact slice of data it is designed for.

Current DB schema (see `synthetic_db_generator.py`):
    Table: containerboard_sales_volumes
        year               INTEGER
        customer_segment   TEXT   (we only store one segment for now)
        volume_tons        INTEGER

All rows where `customer_segment` = "external_domestic_and_export_customers"
represent the yearly sales volumes that are relevant for the task.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DEFAULT_DB_PATH = Path("synthetic_finance.db")
_DEFAULT_SEGMENT = "external_domestic_and_export_customers"


# ---------------------------------------------------------------------------
# Low-level helper (not exposed as a tool) ----------------------------------
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple) -> Optional[int]:
    """Execute *sql* with *params* and return the first column of the first row.

    Returns ``None`` if the query yields no rows.
    """

    conn = sqlite3.connect(_DEFAULT_DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
    finally:
        conn.close()

    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_containerboard_sales_volume(year: int) -> int:
    """Return the containerboard sales volume (in tons) for *year*.

    The figure corresponds to sales *to external domestic and export
    customers* (the only segment stored in the DB so far).
    """

    sql = (
        """
        SELECT volume_tons
          FROM containerboard_sales_volumes
         WHERE year = ?
           AND customer_segment = ?
        """
    )
    result = _query_single_value(sql, (year, _DEFAULT_SEGMENT))
    if result is None:
        raise ValueError(f"No volume data found for year {year}.")
    return int(result)


def calculate_absolute_difference(value_a: int, value_b: int) -> int:
    """Return the absolute numerical difference between *value_a* and *value_b*.

    This is a pure-python helper (does not touch the DB) that exists so that
    an agent can combine it with calls to ``get_containerboard_sales_volume``
    in a *multi-hop* plan: first fetch each volume individually and then feed
    the two results here to obtain the tonnage decrease.
    """
    return abs(value_a - value_b)


__all__ = [
    "get_containerboard_sales_volume",
    "calculate_absolute_difference",
]