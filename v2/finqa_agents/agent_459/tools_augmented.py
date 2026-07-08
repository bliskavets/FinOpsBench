"""tools_augmented.py

Extended toolset that works with the augmented synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The goal is to expose a rich – and partially distracting – API surface for an
agent.  Only a subset of these tools are required to correctly answer the
question, however the rest emulate the typical noise present in a real
analytics environment.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

# -----------------------------------------------------------------------------
# Config
# -----------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# -----------------------------------------------------------------------------

def _ensure_db():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Make sure the corresponding "
            f"synthetic_db_generator_augmented.py has been executed first."
        )


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    _ensure_db()
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple) -> List[Tuple]:
    _ensure_db()
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# -----------------------------------------------------------------------------
# Core tools (needed for the correct multi-hop plan)
# -----------------------------------------------------------------------------

def get_investment_id(entity_name: str, base_date: str = "2005-12-31", base_amount: float = 100.0) -> int:
    """Return the primary key of the baseline $100 investment for a given entity.

    Parameters
    ----------
    entity_name : str
        The textual name of the company/index (e.g., "Masco").
    base_date : str, optional
        Baseline date when the investment was initiated. Defaults to
        "2005-12-31".
    base_amount : float, optional
        Baseline dollar amount. Defaults to 100.0.
    """
    row = _fetch_one(
        """
        SELECT investments.id
        FROM investments
        JOIN entities ON entities.id = investments.entity_id
        WHERE entities.name = ? AND investments.base_date = ? AND investments.base_amount = ?
        """,
        (entity_name, base_date, base_amount),
    )
    if row is None:
        raise ValueError(
            f"Investment baseline not found for entity='{entity_name}', base_date='{base_date}', base_amount={base_amount}."
        )
    return int(row[0])


def get_year_end_investment_value(investment_id: int, year: int) -> float:
    """Retrieve the year-end value for a particular investment ID and year."""
    row = _fetch_one(
        """
        SELECT value FROM investment_values
        WHERE investment_id = ? AND year = ?
        """,
        (investment_id, year),
    )
    if row is None:
        raise ValueError(f"No value recorded for investment_id={investment_id} in {year}.")
    return float(row[0])


def compute_percentage_return(start_value: float, end_value: float) -> float:
    """Compute cumulative percentage return from *start_value* to *end_value*."""
    if start_value == 0:
        raise ZeroDivisionError("Start value cannot be zero when computing return.")
    return (end_value - start_value) / start_value * 100.0


def format_as_percent(value: float, precision: int = 2) -> str:
    """Render a float as a percentage string with the given precision."""
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(value)

# -----------------------------------------------------------------------------
# Supplementary / distraction tools (not needed for the answer but plausible)
# -----------------------------------------------------------------------------

def list_entities(entity_type: str | None = None) -> List[str]:
    """Return all entity names, optionally filtering by *entity_type* ('Company' or 'Index')."""
    if entity_type is None:
        rows = _fetch_all("SELECT name FROM entities;", ())
    else:
        rows = _fetch_all("SELECT name FROM entities WHERE entity_type = ?;", (entity_type,))
    return [r[0] for r in rows]


def get_quarterly_value(entity_name: str, year: int, quarter: int) -> float:
    """Retrieve the value of an investment at a specific year and quarter.

    NOTE: These numbers include random noise and are *not* useful for the final
    shareholder-return computation but may appear tempting to an uninformed
    agent.
    """
    row = _fetch_one(
        """
        SELECT q.value
        FROM quarterly_values q
        JOIN investments i  ON i.id = q.investment_id
        JOIN entities    e  ON e.id = i.entity_id
        WHERE e.name = ? AND q.year = ? AND q.quarter = ?
        """,
        (entity_name, year, quarter),
    )
    if row is None:
        raise ValueError(f"Quarterly value not found for {entity_name} Q{quarter} {year}.")
    return float(row[0])


def get_yearly_dividend(entity_name: str, year: int) -> float:
    """Return the dividend paid by *entity_name* in *year* (purely distracting)."""
    row = _fetch_one(
        """
        SELECT dividend FROM yearly_dividends d
        JOIN entities e ON e.id = d.entity_id
        WHERE e.name = ? AND d.year = ?
        """,
        (entity_name, year),
    )
    if row is None:
        raise ValueError(f"Dividend data not found for {entity_name} in {year}.")
    return float(row[0])

# -----------------------------------------------------------------------------
# Registry of all exported callables (for easy discovery by orchestration libs)
# -----------------------------------------------------------------------------
ALL_TOOLS = [
    # Core / necessary
    get_investment_id,
    get_year_end_investment_value,
    compute_percentage_return,
    format_as_percent,
    # Supplementary / noisy
    list_entities,
    get_quarterly_value,
    get_yearly_dividend,
]