import sqlite3
from typing import List, Dict, Union

"""
===============================================================================
Augmented Tools Layer (STEP 6)
===============================================================================
These helper functions constitute the public interface that an autonomous agent
is allowed to call.  They *encapsulate* the underlying SQLite database created
by `synthetic_db_generator_augmented.py` and therefore prevent the agent from
issuing arbitrary SQL queries.

The toolkit has deliberately been designed so that the target answer (114 %) is
reachable through **multiple** possible trajectories.  Some tools expose very
high-level aggregates, whereas others reveal only low-level facts, forcing the
agent to perform additional reasoning (e.g., summations) before progressing.
Several utility functions that are *not* needed for the optimal solution are
also included to act as decoys.
===============================================================================
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-Level Look-ups
# ---------------------------------------------------------------------------

def get_year_id(calendar_year: int) -> int:
    """Return the internal `year_id` surrogate key for a given calendar year."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "SELECT year_id FROM years WHERE calendar_year = ?", (calendar_year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Calendar year {calendar_year} not found in database.")
    return row[0]


def list_instruments_for_year(calendar_year: int) -> List[str]:
    """List the *names* of all debt instruments that have a maturity in the given year."""
    year_id = get_year_id(calendar_year)
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT i.name
            FROM instruments AS i
            JOIN instrument_maturities AS m ON m.instrument_id = i.instrument_id
            WHERE m.year_id = ?
            """,
            (year_id,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_maturity_for_instrument_and_year(instrument_name: str, calendar_year: int) -> int:
    """Return the scheduled maturity (in thousands) for *one* instrument in *one* year."""
    year_id = get_year_id(calendar_year)
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT m.amount_thousands
            FROM instrument_maturities AS m
            JOIN instruments AS i   ON i.instrument_id = m.instrument_id
            WHERE i.name = ? AND m.year_id = ?
            """,
            (instrument_name, year_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No maturity data for instrument '{instrument_name}' in {calendar_year}."
        )
    return row[0]

# ---------------------------------------------------------------------------
# Mid-Level Aggregates
# ---------------------------------------------------------------------------

def get_total_maturity_for_year(calendar_year: int) -> int:
    """Return the *total* scheduled debt maturity (in thousands) for the year."""
    year_id = get_year_id(calendar_year)
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "SELECT SUM(amount_thousands) FROM instrument_maturities WHERE year_id = ?",
            (year_id,),
        )
        row = cur.fetchone()
    if row is None or row[0] is None:
        raise ValueError(f"No maturity data available for year {calendar_year}.")
    return int(row[0])


def get_total_maturities_by_category(calendar_year: int) -> Dict[str, int]:
    """Return a mapping {category → total_amount_thousands} for one year."""
    year_id = get_year_id(calendar_year)
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT i.category, SUM(m.amount_thousands)
            FROM instrument_maturities AS m
            JOIN instruments AS i ON i.instrument_id = m.instrument_id
            WHERE m.year_id = ?
            GROUP BY i.category
            """,
            (year_id,),
        )
        rows = cur.fetchall()
    return {cat: amt for cat, amt in rows}

# ---------------------------------------------------------------------------
# Generic Math Utilities (DB-agnostic)
# ---------------------------------------------------------------------------

def sum_amounts(amounts: List[Union[int, float]]) -> int:
    """Return the arithmetic sum of a list of numeric values."""
    return int(sum(amounts))


def calculate_relative_percentage(value: Union[int, float], reference: Union[int, float]) -> str:
    """Compute *value* as a percentage of *reference*, rounded to the nearest whole percent."""
    if reference == 0:
        raise ZeroDivisionError("Reference value cannot be zero when computing a percentage.")
    percent = round((value / reference) * 100)
    return f"{percent}%"

# ---------------------------------------------------------------------------
# High-Level Convenience (may act as decoys)
# ---------------------------------------------------------------------------

def list_years_where_maturity_exceeds(threshold_thousands: int) -> List[int]:
    """Return all calendar years whose total maturity is higher than the given threshold."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT y.calendar_year, SUM(m.amount_thousands) AS total
            FROM years             AS y
            JOIN instrument_maturities AS m ON m.year_id = y.year_id
            GROUP BY y.calendar_year
            HAVING total > ?
            ORDER BY y.calendar_year
            """,
            (threshold_thousands,),
        )
        rows = cur.fetchall()
    return [yr for yr, _ in rows]


# The `__all__` variable lets external modules `from tools_augmented import *`
# without unintentionally pulling in private helpers.
__all__ = [
    "get_year_id",
    "list_instruments_for_year",
    "get_maturity_for_instrument_and_year",
    "get_total_maturity_for_year",
    "get_total_maturities_by_category",
    "sum_amounts",
    "calculate_relative_percentage",
    "list_years_where_maturity_exceeds",
]