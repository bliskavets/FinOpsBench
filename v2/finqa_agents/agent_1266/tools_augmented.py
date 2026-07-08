"""tools_augmented.py – Public toolset for the *augmented* synthetic finance DB

Only the functions defined in this file are visible to an LLM agent.  They
present a layered interface so that reaching the final answer requires several
independent calls rather than a single direct query.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Global configuration – path to the SQLite database.  The harness sets the
# environment variable when running the agent; otherwise we fall back to the
# default name used by the generator.
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Internal helpers – NOT exposed to the agent.
###############################################################################

def _fetch_one(query: str, params: Tuple = ()) -> Union[int, float]:
    """Run a query that should return exactly one numeric cell."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError("No data returned for query")
    return row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a query that returns multiple rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# PUBLIC TOOLS – these are the *only* functions an LLM agent can call.  Each
# function contains a concise natural–language docstring describing what the
# tool does.  The agent must combine multiple tools to reach the final answer.
###############################################################################


def list_available_years() -> List[str]:
    """
    Return a list of all calendar years (e.g. "2016", "2018", "thereafter")
    for which the database contains any obligation information.  The order of
    the list mirrors the order found in the underlying table.
    """
    rows = _fetch_all("SELECT label FROM years ORDER BY year_id;")
    return [r[0] for r in rows]


def list_obligation_categories(included_only: bool | None = None) -> List[str]:
    """
    Return a list of obligation category names that exist in the database.  If
    `included_only` is set to True, only categories that are included in the
    company-reported "total future minimum commitments" figure are returned
    (for example, "lease" and "purchase").  If set to False, the function
    returns only categories that are *not* included.  The default of None
    returns all categories regardless of inclusion status.
    """
    if included_only is None:
        query = "SELECT name FROM obligation_types ORDER BY name;"
        params = ()
    else:
        query = (
            "SELECT name FROM obligation_types WHERE included_in_total = ? ORDER BY name;"
        )
        params = (1 if included_only else 0,)
    rows = _fetch_all(query, params)
    return [r[0] for r in rows]


def get_obligation_amount(year: str, category: str) -> float:
    """
    Return the dollar amount (in millions) of the specified obligation category
    for a given year.  Example: get_obligation_amount("2016", "lease")⟶106.0
    """
    query = (
        """
        SELECT o.amount_millions
        FROM obligations o
        JOIN years y   ON y.year_id = o.year_id
        JOIN obligation_types t ON t.type_id = o.type_id
        WHERE y.label = ? AND t.name = ?;
        """
    )
    return _fetch_one(query, (year, category))


def is_category_included_in_total(category: str) -> bool:
    """
    Return True if amounts for the given obligation category are counted in the
    company's published "total future minimum commitments" figures, and False
    otherwise.  Useful for distinguishing core amounts from distracting data.
    """
    query = "SELECT included_in_total FROM obligation_types WHERE name = ?;"
    return bool(_fetch_one(query, (category,)))


def get_reported_total_commitments(year: str) -> float:
    """
    Return the company's *reported* total future minimum commitments (in
    millions) for the specified year.  These values are stored in a dedicated
    table that mirrors the amounts disclosed in the footnote.
    """
    query = (
        "SELECT t.total_millions FROM totals t JOIN years y ON y.year_id = t.year_id WHERE y.label = ?;"
    )
    return _fetch_one(query, (year,))


def sum_included_obligations(year: str) -> float:
    """
    Compute the sum of all obligation categories that are marked as included in
    the totals for a given year.  This is a dynamic calculation and should
    match the number returned by get_reported_total_commitments(year).
    """
    query = (
        """
        SELECT SUM(o.amount_millions)
        FROM obligations o
        JOIN years y   ON y.year_id = o.year_id
        JOIN obligation_types t ON t.type_id = o.type_id
        WHERE y.label = ? AND t.included_in_total = 1;
        """
    )
    return _fetch_one(query, (year,))


def calculate_percentage(part: float, whole: float, precision: int = 0) -> str:
    """
    Calculate the percentage that `part` represents of `whole`.  The result is
    rounded to `precision` decimal places and returned as a string with a %
    sign.  For example: calculate_percentage(106, 867) ⟶ "12%".
    """
    if whole == 0:
        raise ValueError("Cannot calculate percentage with a zero denominator")
    pct = part / whole * 100
    pct_rounded = round(pct, precision)
    if precision == 0:
        pct_rounded = int(pct_rounded)
    return f"{pct_rounded}%"


# ---------------------------------------------------------------------------
# A deliberately irrelevant tool (distraction).  It is *not* required to solve
# the target question, but its presence increases the search space.
# ---------------------------------------------------------------------------

def get_random_misc_obligation(year: str) -> float:
    """
    Return the amount (in millions) of the "misc" obligation category for the
    requested year.  This category is *not* part of the company's reported
    totals and hence is irrelevant to the user question, but it may look
    tempting to an uninformed agent.
    """
    return get_obligation_amount(year, "misc")
