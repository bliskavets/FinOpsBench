import os
import sqlite3
from typing import List, Union

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
# Path to the augmented SQLite DB.  The harness will export the location via
# an environment variable so that the same code works in every environment.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed as public tools
# ---------------------------------------------------------------------------

def _connect():
    """Return a *short-lived* SQLite connection to the synthetic database."""
    return sqlite3.connect(_DB_PATH)


def _fetch_one(query: str, params: tuple) -> Union[float, int, str, None]:
    """Run a query that is expected to yield **exactly one row** and return
    the value from its first column.  If no row matches, *None* is returned."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Public tool abstractions
# ---------------------------------------------------------------------------


def list_all_group_names() -> List[str]:
    """Return the canonical names of all investment groups present in the DB."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM groups ORDER BY name;")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def search_group_by_alias(alias: str) -> str:
    """Resolve any *alias* (alternative spelling) to the **canonical** group name.

    If the supplied string already *is* the canonical name, it is returned as-is.
    Raises ``ValueError`` when the alias cannot be resolved.
    """
    # 1) Try a direct canonical-name match first
    canonical = _fetch_one("SELECT name FROM groups WHERE name = ?;", (alias,))
    if canonical:
        return canonical

    # 2) Look the alias up in the *group_aliases* table
    canonical = _fetch_one(
        """
        SELECT g.name
        FROM group_aliases AS a
        JOIN groups        AS g ON g.id = a.group_id
        WHERE a.alias = ?;
        """,
        (alias,),
    )
    if canonical:
        return canonical

    raise ValueError(f"Unknown investment-group alias: '{alias}'")


def list_metric_names_for_group_year(group_name: str, year: int) -> List[str]:
    """Return all metric identifiers stored for *group_name* and *year*.

    Example: ``['cum_return_base100', 'dividend_yield']``
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT m.metric
        FROM metrics AS m
        JOIN groups AS g  ON g.id  = m.group_id
        JOIN years  AS y  ON y.id  = m.year_id
        WHERE g.name = ? AND y.year = ?
        ORDER BY m.metric;
        """,
        (group_name, year),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_metric_value(group_name: str, year: int, metric_name: str) -> float:
    """Return the *value* for the requested metric of a specific group & year.

    This is a thin abstraction on top of the dimensional *metrics* table.
    Raises ``ValueError`` if the triple (group, year, metric) is not found.
    """
    value = _fetch_one(
        """
        SELECT m.value
        FROM metrics AS m
        JOIN groups AS g ON g.id = m.group_id
        JOIN years  AS y ON y.id = m.year_id
        WHERE g.name = ? AND y.year = ? AND m.metric = ?;
        """,
        (group_name, year, metric_name),
    )
    if value is None:
        raise ValueError(f"No data for group='{group_name}', year={year}, metric='{metric_name}'")
    return float(value)


def convert_cumulative_index_to_total_return(cumulative_value: float) -> float:
    """Convert a *base-100* cumulative index into a *percentage* total return."""
    return round(cumulative_value - 100.0, 2)


def pretty_format_number(value: float) -> str:
    """Format a float so that trailing zeros and any dangling dot are stripped."""
    return f"{value:.2f}".rstrip("0").rstrip(".")

# ---------------------------------------------------------------------------
# A few **decoy tools** that are *not* needed to solve the target question but
# add noise to the agent's search space.
# ---------------------------------------------------------------------------

def get_dividend_yield(group_name: str, year: int) -> float:
    """Return the *dividend yield* for the given group & year (noise tool)."""
    return get_metric_value(group_name, year, "dividend_yield")


def list_years_with_data_for_group(group_name: str) -> List[int]:
    """List all calendar years that have at least one stored metric for group."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT y.year
        FROM years  AS y
        JOIN metrics AS m ON m.year_id = y.id
        JOIN groups  AS g ON g.id    = m.group_id
        WHERE g.name = ?
        GROUP BY y.year
        ORDER BY y.year;
        """,
        (group_name,),
    )
    years = [r[0] for r in cur.fetchall()]
    conn.close()
    return years