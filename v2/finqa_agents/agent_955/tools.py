import sqlite3
from pathlib import Path
from typing import Dict

"""
A lightweight collection of tools that an agent can use to reason about the
financial scenario.  The underlying data live in an SQLite database that is
NOT directly exposed to the agent – every interaction must go through one of
these abstractions.

Each function is purposely kept small and single-purpose so that solving the
problem requires more than one hop (e.g. first retrieve the numbers, then
calculate the percentage change).
"""

# Default location of the synthetic database.  All tools will attempt to open
# this database path.  The DB is created by synthetic_db_generator.py prior to
# running the agent.
_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

###############################################################################
# Helper – internal only (not exposed as a tool)                               #
###############################################################################

def _query_single_value(metric: str, year: int) -> float:
    """Low-level helper to fetch a single numeric value from the DB."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
          FROM financial_metrics
         WHERE metric = ? AND year = ?
        """,
        (metric, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No entry found for metric='{metric}' and year={year}.")
    return float(row[0])

###############################################################################
# Public tools – these are the ONLY functions the agent will see.             #
###############################################################################

def get_industry_segment_operating_profit(year: int) -> float:
    """
    Return the industry segment operating profits (in millions of USD) for the
    specified year.
    """
    return _query_single_value("industry segment operating profits", year)


def get_operating_profits_for_two_years(year1: int, year2: int) -> Dict[int, float]:
    """
    Fetch industry segment operating profits for *both* years provided and
    return them as a dictionary {year: value}.
    """
    return {
        year1: get_industry_segment_operating_profit(year1),
        year2: get_industry_segment_operating_profit(year2),
    }


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """
    Compute the percentage change from *old_value* to *new_value* using the
    formula ((new - old) / old) * 100.
    A positive number represents an increase, a negative number a decrease.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")
    return (new_value - old_value) / old_value * 100

###############################################################################
# If desired, running this file directly provides a quick manual sanity check.#
###############################################################################
if __name__ == "__main__":
    # Quick demonstration / smoke test.
    y2005 = get_industry_segment_operating_profit(2005)
    y2004 = get_industry_segment_operating_profit(2004)
    pct = calculate_percentage_change(y2005, y2004)
    print("2004:", y2004, "| 2005:", y2005, "| % change:", pct)
