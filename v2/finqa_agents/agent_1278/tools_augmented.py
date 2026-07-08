import os
import sqlite3
from typing import List, Union

"""
------------------------------------------------------------------------------
 tools_augmented.py
------------------------------------------------------------------------------
A richer tool-set built on top of the augmented synthetic database produced by
`synthetic_db_generator_augmented.py`.  The functions below are the ONLY public
API that an agent will be allowed to call.  No raw SQL access is provided, so
an agent must compose several tool calls (multi-hop) to ultimately compute the
answer.

Design choices
--------------
1.  Indirection via *metric identifiers*
    ‑ To reach the numeric value the agent first has to translate a textual
      alias (e.g. "Investment Income (Loss) Net") into the internal
      `metric_id`, and only then can query the amount for a specific year.

2.  Arithmetic helpers
    ‑ Basic maths helpers (`subtract`, `percentage_change`) are exposed so the
      agent can combine numeric outputs from different calls.

3.  Distractor utilities
    ‑ A handful of functions operate on the `noisy_numbers` table.  They are
      genuine (they return real data) yet completely irrelevant for the task.
      Their presence is meant to increase the branching factor of the search
      space.

Environment variable
--------------------
The SQLite database file defaults to `synthetic_finance.db` but can be
overridden by setting the environment variable `SYNTHETIC_FINANCE_DB`.
"""

###############################################################################
# Internal helpers (not exposed to the agent)                                 #
###############################################################################

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_one(sql: str, params: tuple) -> Union[int, float, str, None]:
    """Execute *sql* with *params* and return the first column of the first row."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all(sql: str, params: tuple) -> List[tuple]:
    """Execute a query and return *all* rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tool functions                                                       #
###############################################################################

# ---------------------------------------------------------------------------
# Metric lookup utilities                                                     
# ---------------------------------------------------------------------------

def find_metric_id_by_alias(alias: str) -> int:
    """
    Resolve *alias* (case-insensitive) to the canonical *metric_id*.

    Example:
        >>> find_metric_id_by_alias("Investment Income (Loss) Net") -> 4

    Raises ``ValueError`` if the alias is unknown.
    """
    sql = """
        SELECT metric_id
          FROM metric_aliases
         WHERE LOWER(alias) = LOWER(?)
       UNION
        SELECT metric_id
          FROM metrics
         WHERE LOWER(metric_name) = LOWER(?);
    """
    metric_id = _fetch_one(sql, (alias, alias))
    if metric_id is None:
        raise ValueError(f"Alias '{alias}' not found in database")
    return metric_id


def list_aliases_for_metric(metric_id: int) -> List[str]:
    """Return every textual alias associated with *metric_id*."""
    sql = "SELECT alias FROM metric_aliases WHERE metric_id = ? ORDER BY alias;"
    rows = _fetch_all(sql, (metric_id,))
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Numerical retrieval                                                         
# ---------------------------------------------------------------------------

def get_metric_amount(year: int, metric_id: int) -> float:
    """
    Fetch the reported amount (in millions) for the *metric_id* & *year* pair.

    Example:
        >>> metric_id = find_metric_id_by_alias("investment income net")
        >>> get_metric_amount(2008, metric_id)  # -> 89.0
    """
    sql = (
        "SELECT amount_millions FROM financial_data "
        "WHERE year_id = ? AND metric_id = ?;"
    )
    amount = _fetch_one(sql, (year, metric_id))
    if amount is None:
        raise ValueError(f"No value found for year {year} and metric_id {metric_id}")
    return float(amount)


# ---------------------------------------------------------------------------
# Arithmetic helpers                                                          
# ---------------------------------------------------------------------------

def subtract(minuend: float, subtrahend: float) -> float:
    """Return *minuend – subtrahend*."""
    return minuend - subtrahend


def percentage_change(new_value: float, old_value: float) -> float:
    """Compute the signed percentage change from *old_value* to *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change")
    return ((new_value - old_value) / abs(old_value)) * 100.0


# ---------------------------------------------------------------------------
# Distractor utilities (genuine but irrelevant for the target question)       
# ---------------------------------------------------------------------------

def list_noisy_descriptions() -> List[str]:
    """Return the textual descriptions stored in the `noisy_numbers` table."""
    rows = _fetch_all("SELECT description FROM noisy_numbers ORDER BY id;", ())
    return [r[0] for r in rows]


def get_noisy_value(description: str) -> float:
    """Given a *description*, return its arbitrary numeric value from the DB."""
    sql = "SELECT bogus_value FROM noisy_numbers WHERE description = ?;"
    value = _fetch_one(sql, (description,))
    if value is None:
        raise ValueError(f"Description '{description}' not found in noisy_numbers")
    return float(value)
