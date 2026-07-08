import os
import sqlite3
from typing import List, Union

# -----------------------------------------------------------------------------
# tools_augmented.py – richer toolset for the augmented synthetic environment.
# -----------------------------------------------------------------------------
# The goal of this module is to expose a *layered* collection of helper
# functions ("tools") that an agent can invoke.  Some of them are essential to
# obtain the final answer, while others are only loosely related to the core
# task and therefore serve as potential distractions.
#
# The correct solution path (for the private-equity change question) requires
# **multiple** tool invocations:
#   1.  get_quarterly_fair_values → four numbers for a given (category, year)
#   2.  compute_sum                → transform list → annual total
#   3.  compute_difference         → derive year-on-year delta
#   4.  absolute_value             → ensure non-negative result
#
# NOTE:  Tools must *not* expose raw SQL statements to the agent.
# -----------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Internal helpers (not exposed)
###############################################################################

def _connect_db():
    """Return a read-only SQLite connection to the finance DB."""
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Core finance-related tools
###############################################################################

def list_all_fund_categories() -> List[str]:
    """Return the list of all fund category names present in the database."""
    with _connect_db() as conn:
        cur = conn.execute("SELECT name FROM fund_categories ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_quarterly_fair_values(category: str, year: int) -> List[float]:
    """Return the four quarterly fair-value numbers (in millions) for the
    specified `category` and `year`.

    Example result:  [1700.5, 1700.5, 1700.5, 1578.5]
    """
    cat = category.strip().lower()
    with _connect_db() as conn:
        cur = conn.execute(
            """
            SELECT fqr.quarter, fqr.fair_value_mn
            FROM   fund_quarterly_reports AS fqr
            JOIN   fund_categories        AS fc  ON fc.id = fqr.category_id
            WHERE  lower(fc.name) = ?
              AND  fqr.fiscal_year = ?
            ORDER BY fqr.quarter
            """,
            (cat, year),
        )
        rows = cur.fetchall()
        if len(rows) != 4:
            raise ValueError(
                f"Expected 4 quarterly rows for category='{category}', year={year}; got {len(rows)}."
            )
        return [float(v) for _q, v in rows]


def compute_sum(values: List[Union[int, float]]) -> float:
    """Return the arithmetic sum of the supplied numeric list."""
    return float(sum(values))


def compute_difference(a: Union[int, float], b: Union[int, float]) -> float:
    """Return the simple (non-absolute) difference:  a − b."""
    return float(a) - float(b)


def absolute_value(x: Union[int, float]) -> float:
    """Return the absolute value of the provided number."""
    return abs(float(x))

###############################################################################
# Supplementary / distractor tools
###############################################################################

def get_macro_indicator(year: int, indicator_name: str) -> float:
    """Fetch a macro-economic indicator (e.g., 'GDP_GROWTH') for the given year.
    This information is *not* required for the private-equity question, but is
    exposed to increase the search space.
    """
    ind = indicator_name.strip().upper()
    with _connect_db() as conn:
        cur = conn.execute(
            """
            SELECT indicator_value
            FROM   macro_economic_indicators
            WHERE  calendar_year = ? AND upper(indicator_name) = ?
            """,
            (year, ind),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No macro indicator '{indicator_name}' for year {year}.")
        return float(row[0])


def get_fx_rate(year: int, currency_pair: str) -> float:
    """Return the annual average FX rate for the specified currency pair."""
    pair = currency_pair.strip().upper()
    with _connect_db() as conn:
        cur = conn.execute(
            """
            SELECT fx_rate
            FROM   exchange_rates
            WHERE  calendar_year = ? AND upper(currency_pair) = ?
            """,
            (year, pair),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No FX data found for pair '{currency_pair}' in {year}.")
        return float(row[0])

###############################################################################
# Exported symbol list (for the agent)
###############################################################################

__all__ = [
    # primary path tools
    "list_all_fund_categories",
    "get_quarterly_fair_values",
    "compute_sum",
    "compute_difference",
    "absolute_value",
    # distractors
    "get_macro_indicator",
    "get_fx_rate",
]
