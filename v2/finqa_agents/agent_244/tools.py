"""Tools for querying the synthetic finance database and doing simple math.
All tools are intentionally low-level and limited in scope so that an
agent must chain multiple calls to obtain the final answer.
"""

import os
import sqlite3
from typing import Optional

# The database path can be overridden through the environment to make testing
# easier.  By default we use the filename that the DB generators write to.
DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_value(key: str) -> Optional[int]:
    """Internal helper – fetch an integer value from the `company_overview` table.
    Returns None if the key does not exist.
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Did you run the DB generator?"
        )

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        "SELECT value FROM company_overview WHERE key = ? LIMIT 1", (key,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        return None
    return int(row[0])


# ---------------------------------------------------------------------------
# Publicly exposed tools
# ---------------------------------------------------------------------------

def get_containerboard_mills_count() -> int:
    """Return the number of containerboard mills the company owns."""
    value = _fetch_value("containerboard_mills")
    if value is None:
        raise ValueError("Containerboard mills count not found in database.")
    return value


def get_corrugated_manufacturing_operations_count() -> int:
    """Return the number of corrugated manufacturing operations the company owns."""
    value = _fetch_value("corrugated_manufacturing_operations")
    if value is None:
        raise ValueError(
            "Corrugated manufacturing operations count not found in database."
        )
    return value


def add_numbers(a: int, b: int) -> int:
    """Return the sum of two integers.

    Although trivially simple, providing this as a tool forces an agent to
    perform an additional reasoning step instead of adding the integers
    in its own scratch-pad.
    """
    return a + b


__all__ = [
    "get_containerboard_mills_count",
    "get_corrugated_manufacturing_operations_count",
    "add_numbers",
]