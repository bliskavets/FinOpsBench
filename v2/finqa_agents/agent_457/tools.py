import os
import sqlite3
from pathlib import Path

# All tools interact with the small SQLite database created by synthetic_db_generator.py
# The DB file is expected to be named ``synthetic_finance.db`` and to live in the
# current working directory.  You can override this location by setting the
# ``SYNTHETIC_FINANCE_DB_PATH`` environment variable.

_DB_PATH = Path(
    os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")
).expanduser().resolve()


# ---------------------------------------------------------------------------
# Helper (internal) ----------------------------------------------------------
# ---------------------------------------------------------------------------

def _run_single_value_query(sql: str, params: tuple):
    """Run *one* SQL query expected to return a single scalar value."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance DB not found at {_DB_PATH}. Did you run the generator?"
        )

    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()

    if row is None or row[0] is None:
        raise ValueError("No data returned from the database for the given parameters.")

    return row[0]


# ---------------------------------------------------------------------------
# Public tools ---------------------------------------------------------------
# ---------------------------------------------------------------------------

def get_goodwill_millions(reporting_unit: str) -> int:
    """
    Return the goodwill assigned to a reporting unit (in *millions* of dollars).

    Example usage:
        >>> get_goodwill_millions("emea regional consumer banking")
        338
    """
    sql = "SELECT goodwill_millions FROM reporting_units WHERE lower(name) = lower(?)"
    return int(_run_single_value_query(sql, (reporting_unit,)))


def get_fair_value_percent(reporting_unit: str) -> int:
    """
    Return the fair-value-to-book *percentage* associated with a reporting unit.

    Example usage:
        >>> get_fair_value_percent("emea regional consumer banking")
        168
    """
    sql = "SELECT fair_value_percent FROM reporting_units WHERE lower(name) = lower(?)"
    return int(_run_single_value_query(sql, (reporting_unit,)))


def multiply_numbers(a: int, b: int) -> int:
    """
    Multiply two integer values and return the product.

    This seemingly trivial arithmetic helper is intentionally exposed as a tool so
    that an agent must orchestrate *multiple* tool calls (data retrieval +
    calculation) to reach the final answer.
    """
    return int(a * b)
