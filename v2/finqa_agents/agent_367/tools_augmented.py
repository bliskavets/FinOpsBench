import os
import re
import sqlite3
from typing import Dict, List, Tuple, Optional

# ---------------------------------------------------------------------------
#  Configuration – an environment variable can override the DB location so
#  that the same code works under the unit-test harness and in the real agent
#  execution container.
# ---------------------------------------------------------------------------
DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
#  Low-level helpers (private – not exposed to the agent directly)
# ---------------------------------------------------------------------------

def _connect():
    """Open a *read-only* connection to the SQLite database."""
    # We purposefully open in read-only mode to guard against accidents.
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    rows = _fetch_all(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
#  PUBLIC TOOLS – these are the only entry points the agent will see.
#  Each tool is a *small* abstraction so that an agent has to compose them.
# ---------------------------------------------------------------------------

# 1. Discovery helpers -------------------------------------------------------

def list_available_years() -> List[int]:
    """Return every fiscal year that is present in the database, sorted ascending."""
    rows = _fetch_all("SELECT year FROM years ORDER BY year")
    return [r[0] for r in rows]


def search_metrics(keyword: str) -> List[Dict]:
    """Return a list of metrics whose *name* or *description* matches the keyword (case-insensitive).

    Each element of the returned list is a dictionary with keys:
        - metric_id
        - name
        - description

    The tool intentionally performs a *LIKE* search so that the agent has to
    formulate a good keyword (e.g. "basic net income"). Multiple metrics may
    match – the agent must disambiguate.
    """
    pattern = f"%{keyword.lower()}%"
    rows = _fetch_all(
        """
        SELECT metric_id, name, description
        FROM metrics
        WHERE lower(name)        LIKE ?
           OR lower(description) LIKE ?
        ORDER BY metric_id
        """,
        (pattern, pattern),
    )
    return [
        {"metric_id": r[0], "name": r[1], "description": r[2]} for r in rows
    ]


# 2. Data retrieval helpers --------------------------------------------------

def get_metric_values(metric_id: int, years: List[int]) -> Dict[int, float]:
    """Fetch *value* for the given metric_id for each year in *years*.

    A dictionary {year: value} is returned. If a requested year is not
    available it is silently omitted – letting the caller decide what to do.
    """
    placeholders = ",".join(["?"] * len(years))
    query = (
        f"SELECT year, value FROM metric_values "
        f"WHERE metric_id = ? AND year IN ({placeholders})"
    )
    params = (metric_id, *years)
    rows = _fetch_all(query, params)
    return {year: val for year, val in rows}


def get_metric_value(metric_id: int, year: int) -> float:
    """Return a single numeric value for (metric_id, year). Raises if missing."""
    row = _fetch_one(
        "SELECT value FROM metric_values WHERE metric_id = ? AND year = ?",
        (metric_id, year),
    )
    if row is None:
        raise ValueError(
            f"No entry for metric_id={metric_id} in year {year} was found."
        )
    return row[0]


# 3. Convenience wrappers for *common traps* ---------------------------------

def get_revenue(year: int) -> float:
    """Return total revenues for the specified year (thousands of USD)."""
    metric_id = _metric_id_by_exact_name("revenues")
    return get_metric_value(metric_id, year)


def get_diluted_net_income_available_for_common_shares(year: int) -> float:
    """Return *diluted* net income available for common shares (distractor)."""
    metric_id = _metric_id_by_exact_name(
        "diluted_net_income_available_for_common_shares"
    )
    return get_metric_value(metric_id, year)


# 4. Generic numerical utilities --------------------------------------------

def calculate_percent_change(previous_value: float, current_value: float) -> float:
    """Compute percent change using *current_value* as the base.

    The formula:
        (previous_value - current_value) / current_value * 100

    Matches the convention required for the Duke Realty task (result 42.6%).
    """
    return (previous_value - current_value) / current_value * 100


# ---------------------------------------------------------------------------
#  Internal helpers used by the public wrappers
# ---------------------------------------------------------------------------

def _metric_id_by_exact_name(metric_name: str) -> int:
    row = _fetch_one("SELECT metric_id FROM metrics WHERE name = ?", (metric_name,))
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in DB.")
    return row[0]


# ---------------------------------------------------------------------------
#  A playful, completely irrelevant distraction tool -------------------------
# ---------------------------------------------------------------------------

_quotes = [
    "It is better to be vaguely right than exactly wrong.",
    "In theory there is no difference between theory and practice. In practice there is.",
    "Facts are stubborn things, but statistics are pliable.",
]

def get_random_finance_quote() -> str:
    """Return an inspirational finance-related quote (pure distraction)."""
    import random

    return random.choice(_quotes)
