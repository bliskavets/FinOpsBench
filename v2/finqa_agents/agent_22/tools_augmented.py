import sqlite3
from typing import List, Tuple, Optional

"""
A richer collection of high-level abstractions ("tools") on top of the
augmented synthetic finance database generated in
`synthetic_db_generator_augmented.py`.

The design purposefully splits the retrieval path into several discrete
operations so that a language-model agent must combine multiple tool calls in
order to reach the final answer.
"""

DB_PATH = "synthetic_finance.db"  # Expected default path to the SQLite file

###############################################################################
# Low-level helpers                                                          #
###############################################################################

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Run `query` expecting **one** row.  Returns the first (and only) row or
    `None` if no data rows were produced.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run `query` and return *all* rows as a list of tuples."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public Tools                                                               #
###############################################################################

# ---------------------------------------------------------------------------
# Metric discovery & navigation                                              #
# ---------------------------------------------------------------------------

def list_metric_names() -> List[str]:
    """Return all metric names stored in the database (alphabetically)."""
    rows = _fetch_all("SELECT metric_name FROM metrics ORDER BY metric_name ASC", ())
    return [r[0] for r in rows]


def get_metric_id(metric_name: str) -> int:
    """Look up the *numeric* identifier for the supplied metric name.

    Raises:
        ValueError: if the metric name is unknown.
    """
    row = _fetch_one("SELECT metric_id FROM metrics WHERE metric_name = ?", (metric_name,))
    if row is None:
        raise ValueError(f"Unknown metric '{metric_name}'.")
    return int(row[0])


def list_years_for_metric(metric_id: int) -> List[int]:
    """List all fiscal years for which a value exists for the given metric."""
    rows = _fetch_all(
        "SELECT year FROM metric_values WHERE metric_id = ? ORDER BY year ASC",
        (metric_id,),
    )
    return [int(r[0]) for r in rows]


def get_metric_value(metric_id: int, year: int) -> int:
    """Retrieve the *value* for a given (metric, year) pair (in stored units)."""
    row = _fetch_one(
        "SELECT value FROM metric_values WHERE metric_id = ? AND year = ?",
        (metric_id, year),
    )
    if row is None:
        raise ValueError(f"Value not found for metric_id={metric_id} year={year}")
    return int(row[0])

# ---------------------------------------------------------------------------
# Simple arithmetic helpers                                                  #
# ---------------------------------------------------------------------------

def compute_difference(later_value: int, earlier_value: int) -> int:
    """Return the arithmetic difference (later – earlier)."""
    return later_value - earlier_value

# ---------------------------------------------------------------------------
# Distraction / supplementary tools                                          #
# ---------------------------------------------------------------------------

def get_required_collateral(year: int, downgrade_level: str) -> int:
    """Return the hypothetical extra collateral (USD millions) that would have
    been required for a downgrade of the specified level in `year`.

    This information is *not* needed for the main question; it is provided to
    increase the breadth of the toolset.
    """
    row = _fetch_one(
        "SELECT required_collateral FROM downgrade_impact WHERE year = ? AND downgrade_level = ?",
        (year, downgrade_level),
    )
    if row is None:
        raise ValueError("No downgrade data for the given parameters.")
    return int(row[0])


def compare_metric_between_years(metric_name: str, year_new: int, year_old: int) -> int:
    """Convenience wrapper: returns the delta for `metric_name` between the two
    years by internally chaining other primitive tools.  *Still* keeps the
    two-hop path available because an agent could also decide to break the
    task down manually using the lower-level tools above.
    """
    m_id = get_metric_id(metric_name)
    val_new = get_metric_value(m_id, year_new)
    val_old = get_metric_value(m_id, year_old)
    return compute_difference(val_new, val_old)


# ---------------------------------------------------------------------------
# Helper to expose DB file location (informational)                           #
# ---------------------------------------------------------------------------

def get_database_path() -> str:
    """Return the absolute path to the underlying SQLite database file."""
    return DB_PATH
