"""tools_augmented.py

A richer collection of agent-callable tools that work with the *augmented*
synthetic finance database created by ``synthetic_db_generator_augmented.py``.
The compulsory path to the correct answer requires *multiple hops*:
    1️⃣  Look-up the internal ``metric_id`` for the string "tier_1_capital".
    2️⃣  Use that ``metric_id`` twice (years 2012 & 2013) to obtain the raw
        numeric figures from the ``capital_values`` table.
    3️⃣  Feed the two numbers into a helper that calculates the percentage
        change.

Several extra, but ultimately irrelevant, tools are also exposed to increase
surface area and make the environment more challenging for an LLM agent.

An agent framework (e.g. huggingface/smol-agents) can introspect the
``__all__`` list to discover what is available.
"""
from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers ( *not* exported )
# ---------------------------------------------------------------------------

_DEF_DB = "synthetic_finance.db"


def _db_path() -> Path:
    """Return the absolute path to the SQLite database.

    The path can be overridden at runtime by setting the env-var
    ``FINANCE_DB_PATH`` so that external test harnesses may point to a
    temporary copy.
    """
    return Path(os.environ.get("FINANCE_DB_PATH", _DEF_DB)).resolve()


def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Execute *query* with *params* and return the first row (or ``None``)."""
    db_file = _db_path()
    if not db_file.exists():
        raise FileNotFoundError(
            f"Database file not found at {db_file}. Have you run the generator?"
        )

    with closing(sqlite3.connect(db_file)) as conn, closing(conn.cursor()) as cur:
        cur.execute(query, params)
        return cur.fetchone()


# ---------------------------------------------------------------------------
# Public agent-callable tools
# ---------------------------------------------------------------------------

__all__ = [
    "get_metric_id",
    "fetch_capital_value",  # two-hop retrieval path
    "calculate_percentage_change",
    # === distractions / auxiliary ===
    "list_available_metrics",
    "get_metric_description",
    "get_currency_rate",
    "convert_usd_to_currency",
    "list_adjustments",
]


def get_metric_id(metric_name: str) -> int:
    """Return the *metric_id* that corresponds to *metric_name*.

    Example
    -------
    >>> get_metric_id("tier_1_capital")
    1
    """
    row = _fetch_one(
        "SELECT metric_id FROM metrics WHERE name = ?;",
        (metric_name,),
    )
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return int(row[0])


def fetch_capital_value(metric_id: int, year: int) -> float:
    """Fetch the value (in millions of USD) for the given *metric_id*/*year*."""
    row = _fetch_one(
        "SELECT value_millions FROM capital_values WHERE metric_id = ? AND year = ?;",
        (metric_id, year),
    )
    if row is None:
        raise ValueError(
            f"No capital value recorded for metric_id={metric_id} in {year}."
        )
    return float(row[0])


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Return the percentage change from *old_value* → *new_value*.

    Positive values indicate growth; negative values indicate decline.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# --------------  Extras below this line are mostly distractions --------------
# ---------------------------------------------------------------------------


def list_available_metrics() -> List[str]:
    """Return a lexicographically-sorted list of all metric names in the DB."""
    db_file = _db_path()
    with closing(sqlite3.connect(db_file)) as conn, closing(conn.cursor()) as cur:
        cur.execute("SELECT name FROM metrics ORDER BY name ASC;")
        return [r[0] for r in cur.fetchall()]


def get_metric_description(metric_name: str) -> str:
    """Return the free-text description for *metric_name* (if any)."""
    row = _fetch_one(
        "SELECT description FROM metrics WHERE name = ?;",
        (metric_name,),
    )
    return "" if row is None else str(row[0])


def get_currency_rate(year: int, currency: str) -> float:
    """Return the USD→currency exchange *rate* for a given *year*.

    Raises ``ValueError`` if the pair is not present.
    """
    row = _fetch_one(
        "SELECT rate FROM currency_rates WHERE year = ? AND currency = ?;",
        (year, currency.upper()),
    )
    if row is None:
        raise ValueError(f"Rate for {currency} in {year} not found.")
    return float(row[0])


def convert_usd_to_currency(amount_millions: float, year: int, currency: str) -> float:
    """Convert *amount_millions* USD into the target *currency* for *year*."""
    rate = get_currency_rate(year, currency)
    return amount_millions * rate


def list_adjustments(metric_name: str, year: int) -> List[float]:
    """Return a list of adjustment amounts (possibly empty) for the metric/year."""
    metric_id = get_metric_id(metric_name)
    db_file = _db_path()
    with closing(sqlite3.connect(db_file)) as conn, closing(conn.cursor()) as cur:
        cur.execute(
            "SELECT amount FROM adjustments WHERE metric_id = ? AND year = ?;",
            (metric_id, year),
        )
        return [row[0] for row in cur.fetchall()]
