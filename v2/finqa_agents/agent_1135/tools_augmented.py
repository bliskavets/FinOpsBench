import sqlite3
from typing import List, Union

"""###############################################################################
Augmented tools for interacting with the synthetic finance database
###############################################################################
The tools in this module deliberately expose the underlying schema only through
small, composable helper functions.  In order to retrieve a particular cash-flow
value a user has to:

1. Obtain the *metric* identifier (metrics.id) via `get_metric_id_by_name()`
2. Obtain the *period* identifier  (periods.id) via `get_period_id()`
3. Pass both identifiers to `get_cash_flow_value()` to fetch the numeric value.
4. (optionally) Turn the raw figures into a human-readable percentage using
   `calculate_percentage()`.

A few extra helper utilities are exposed to increase the branching factor of
possible reasoning paths (e.g. listing all available metric names).  These are
*not* required for the optimal plan that leads to the correct answer, but they
act as plausible distractors for an agent.
"""

# ---------------------------------------------------------------------------
# Internal constants / helpers
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # generator is supposed to create the DB here


def _fetch_one(sql: str, params: tuple) -> tuple:
    """Run a SELECT query that must return exactly one row and return that row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows: %s – params=%s" % (sql, params))
        return row


# ---------------------------------------------------------------------------
# Public API – the actual *tools* an agent can call
# ---------------------------------------------------------------------------

def list_all_metric_names() -> List[str]:
    """Return a list of **all** metric names present in the DB (distractor tool).

    The list includes both relevant metrics (e.g. 'adjusted_consolidated') and
    irrelevant ones (e.g. 'capex', 'ebitda').  Nothing in the documentation
    identifies which ones are needed for any given question – the calling agent
    has to decide that on its own.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics ORDER BY name ASC")
        return [row[0] for row in cur.fetchall()]


def get_metric_id_by_name(metric_name: str) -> int:
    """Return the *internal* ID associated with a metric name.

    Example:
        >>> get_metric_id_by_name('non_tower')  # → 2 (value depends on data)
    """
    row = _fetch_one("SELECT id FROM metrics WHERE name = ?", (metric_name,))
    return int(row[0])


def get_period_id(months: int, period_end: str) -> int:
    """Return the *internal* ID for a reporting period given its definition.

    Parameters
    ----------
    months : int
        Duration of the period in months (must match the DB entry: 3, 6, 9, 12 …)
    period_end : str
        End date of the period in ISO format (YYYY-MM-DD)
    """
    row = _fetch_one(
        "SELECT id FROM periods WHERE months = ? AND period_end = ?",
        (months, period_end),
    )
    return int(row[0])


def get_cash_flow_value(metric_id: int, period_id: int) -> int:
    """Return the cash-flow figure (in thousands USD) for the given keys."""
    row = _fetch_one(
        "SELECT value FROM cash_flows WHERE metric_id = ? AND period_id = ?",
        (metric_id, period_id),
    )
    return int(row[0])


def calculate_percentage(part: Union[int, float], whole: Union[int, float], decimal_places: int = 1) -> str:
    """Format *part* as a percentage of *whole* with the desired precision.

    The result is returned as a string, e.g. "-3.7%".
    """
    if whole == 0:
        raise ZeroDivisionError("The 'whole' value cannot be zero when computing a percentage.")
    pct = part / whole * 100
    return f"{pct:.{decimal_places}f}%"