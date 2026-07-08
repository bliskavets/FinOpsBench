"""tools_augmented.py

A richer set of helper-tools that sit on top of the *augmented* synthetic
SQLite database created by `synthetic_db_generator_augmented.py`.
The goal is to expose small, composable functions that an autonomous agent
can combine (in multiple hops) to derive the final answer.

Only a subset of these tools is strictly required to solve the task – the
others are plausible, domain-appropriate distractors.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import List, Optional

################################################################################
# Internal helpers (NOT meant to be called by the agent directly)              #
################################################################################

DB_PATH = "synthetic_finance.db"


@lru_cache(maxsize=1)
def _get_connection(path: Optional[str] = None) -> sqlite3.Connection:  # noqa: D401
    """Return a cached SQLite connection to the synthetic finance database."""

    conn = sqlite3.connect(path or DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@lru_cache(maxsize=128)
def _get_entity_id(entity_name: str) -> int:
    """Resolve the *numeric* ID for a given entity name (case-insensitive).

    Raises
    ------
    ValueError
        If the entity cannot be found in the DB.
    """

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT entity_id FROM entities WHERE LOWER(name) = LOWER(?)", (entity_name,)  # type: ignore[arg-type]
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown entity: {entity_name!r}")
    return int(row["entity_id"])


################################################################################
# Exposed tools – can be invoked via the agent                                 #
################################################################################

def list_entities_by_category(category: str) -> List[str]:
    """Return all entity names that belong to the specified *category*.

    Example
    -------
    >>> list_entities_by_category("index")
    ["s&p_500_index", "kbw_bank_index", ...]
    """

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM entities WHERE LOWER(category) = LOWER(?) ORDER BY name", (category,)
    )
    return [row["name"] for row in cur.fetchall()]


def get_price(entity_name: str, year: int) -> float:
    """Retrieve the price/value (in USD) for *entity_name* at a specific *year*.

    Example
    -------
    >>> get_price("jpmorgan_chase", 2017)
    203.07
    """

    entity_id = _get_entity_id(entity_name)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT value FROM price_history WHERE entity_id = ? AND year = ?", (entity_id, year)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No price stored for {entity_name!r} in {year}")
    return float(row["value"])


def get_dividend(entity_name: str, year: int) -> float:
    """Return the dividend paid by *entity_name* during *year* (distractor tool)."""

    entity_id = _get_entity_id(entity_name)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT dividend FROM dividend_history WHERE entity_id = ? AND year = ?",
        (entity_id, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Dividend data missing for {entity_name} in {year}")
    return float(row["dividend"])


def list_index_components(index_name: str) -> List[str]:
    """List the component companies that constitute *index_name* (distractor tool)."""

    index_id = _get_entity_id(index_name)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT e.name
        FROM index_composition AS ic
        JOIN entities AS e ON e.entity_id = ic.component_id
        WHERE ic.index_id = ?
        ORDER BY e.name
        """,
        (index_id,),
    )
    return [row["name"] for row in cur.fetchall()]


def calculate_percentage_decrease(initial_value: float, final_value: float) -> float:
    """Compute the *percentual decrease* from *initial_value* to *final_value*.

    Formula
    -------
    pct = ((initial − final) / initial) × 100
    
    Raises
    ------
    ValueError
        If *initial_value* equals 0.
    """

    if initial_value == 0:
        raise ValueError("initial_value cannot be zero when computing percentage decrease")
    return ((initial_value - final_value) / initial_value) * 100


def absolute_difference(val1: float, val2: float) -> float:
    """Return the absolute numerical difference between *val1* and *val2*."""

    return abs(val1 - val2)


def format_percentage(value: float, decimals: int = 1) -> str:
    """Round *value* to the requested precision and append a percent sign.

    Example
    -------
    >>> format_percentage(2.3456, 1)
    '2.3%'
    """

    return f"{round(value, decimals)}%"