import os
import sqlite3
from datetime import datetime
from pathlib import Path

"""
A collection of abstraction-layer helpers ("tools") that an agent can
invoke in order to retrieve or derive information from the **augmented**
synthetic finance database produced by
``synthetic_db_generator_augmented.py``.

The goal is to *hide* the raw SQL schema from the language-model agent
while still exposing enough building blocks for it to reconstruct the
answer to the downstream question.

Each public function below is meant to be callable by name by an agent.
All docstrings are intentionally human-readable so they can be surfaced
as tool descriptions.
"""

# ---------------------------------------------------------------------------
# Path resolution -----------------------------------------------------------
# ---------------------------------------------------------------------------

_DB_PATH = Path(os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")).expanduser().resolve()


# ---------------------------------------------------------------------------
# Low-level helper (internal) ----------------------------------------------
# ---------------------------------------------------------------------------

def _fetch_scalar(sql: str, params: tuple):
    """Execute *one* SQL query that is expected to yield exactly one value."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance DB not found at {_DB_PATH}. Have you run the DB generator?"
        )

    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()

    if row is None or row[0] is None:
        raise ValueError("No data returned for the supplied parameters.")

    return row[0]


def _get_unit_id(reporting_unit_name: str) -> int:
    """Internal convenience wrapper: translate human label → primary-key ID."""
    sql = "SELECT id FROM reporting_units WHERE lower(name) = lower(?)"
    return int(_fetch_scalar(sql, (reporting_unit_name,)))


# ---------------------------------------------------------------------------
# Public tool functions -----------------------------------------------------
# ---------------------------------------------------------------------------

def get_goodwill_on_date(reporting_unit_name: str, effective_date: str) -> int:
    """
   Return the amount of recognised goodwill (in *millions* of USD) that was
    allocated to a given reporting unit *on a specific balance-sheet date*.

    The ``effective_date`` must be provided in ISO-8601 format
    ``YYYY-MM-DD`` (e.g. "2010-12-31").
    """
    # Ensure the date is syntactically valid (helps the agent spot mistakes)
    try:
        datetime.strptime(effective_date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("'effective_date' must be in YYYY-MM-DD format.") from exc

    unit_id = _get_unit_id(reporting_unit_name)
    sql = (
        "SELECT amount_mln FROM goodwill_balances "
        "WHERE unit_id = ? AND effective_date = ?"
    )
    return int(_fetch_scalar(sql, (unit_id, effective_date)))


def get_latest_goodwill(reporting_unit_name: str) -> int:
    """
   Return the *most recent* goodwill amount (in millions of USD) recorded
    for the specified reporting unit, regardless of date.

    This can be handy when the relevant date is unknown but – be careful –
    may yield a value from an *irrelevant* period.
    """
    unit_id = _get_unit_id(reporting_unit_name)
    sql = (
        "SELECT amount_mln FROM goodwill_balances "
        "WHERE unit_id = ? ORDER BY effective_date DESC LIMIT 1"
    )
    return int(_fetch_scalar(sql, (unit_id,)))


def get_fair_value_percent_on_date(reporting_unit_name: str, test_date: str) -> int:
    """
   Return the *fair-value-to-book* percentage that was observed during the
    impairment test performed on ``test_date`` for the chosen reporting
    unit.

    Example usage:
        >>> get_fair_value_percent_on_date("EMEA Regional Consumer Banking", "2010-12-31")
        168
    """
    try:
        datetime.strptime(test_date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("'test_date' must be in YYYY-MM-DD format.") from exc

    unit_id = _get_unit_id(reporting_unit_name)
    sql = (
        "SELECT fair_value_percent FROM fair_value_tests "
        "WHERE unit_id = ? AND test_date = ?"
    )
    return int(_fetch_scalar(sql, (unit_id, test_date)))


def get_allocated_book_value_on_date(reporting_unit_name: str, test_date: str) -> int:
    """
   Return the *allocated book value* (in millions of USD) that formed the
    basis for the fair-value test carried out on ``test_date``.

    This metric is *not* required for the target question but might be
    useful for broader financial analysis.
    """
    unit_id = _get_unit_id(reporting_unit_name)
    sql = (
        "SELECT allocated_book_value_mln FROM fair_value_tests "
        "WHERE unit_id = ? AND test_date = ?"
    )
    return int(_fetch_scalar(sql, (unit_id, test_date)))


def list_reporting_units_by_region(region_code: str):
    """
   Return a list of reporting-unit names that fall under the supplied
    geographic region code (e.g. "EMEA", "APAC", "NA").  Primarily a
    helper for exploration and therefore *non-essential* to answer the
    headline question.
    """
    sql = "SELECT name FROM reporting_units WHERE upper(region) = upper(?) ORDER BY name"

    if not _DB_PATH.exists():
        raise FileNotFoundError("Synthetic DB missing – run the generator first.")

    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, (region_code,))
    rows = cur.fetchall()
    conn.close()

    return [row[0] for row in rows]


def multiply_numbers(a: int, b: int) -> int:
    """
   Multiply two integers and return the product as an ``int``.

    The presence of this seemingly trivial mathematical routine forces an
    agent to orchestrate **multiple** tool calls (data retrieval +
    arithmetic) rather than being spoon-fed the final quantity.
    """
    return int(a * b)
