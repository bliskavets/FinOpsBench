"""tools_augmented.py

High-level, human-readable tools that sit on top of the **augmented** synthetic
finance database created by ``synthetic_db_generator_augmented.py``.  The goal is
three-fold:

1. Keep direct SQL away from the agent – every interaction must go through a
   purpose-built helper.
2. Provide *just enough* functionality to compute the correct answer while
   forcing the agent to chain multiple calls (≥2 hops).
3. Sprinkle in a few realistic-looking, yet ultimately irrelevant, tools to
   widen the search space and thus increase task complexity.

All monetary figures are stored and returned in **USD millions**.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers – NOT exposed to the agent directly                        #
###############################################################################

def _ensure_db_exists() -> None:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found.  Run the database generator first."
        )


def _get_connection() -> sqlite3.Connection:
    _ensure_db_exists()
    return sqlite3.connect(_DB_PATH)

###############################################################################
# Public tool functions available to an agent                                 #
###############################################################################

# ---- Core toolset (needed for the correct solution) -------------------------

def search_metrics(keyword: str) -> List[str]:
    """Return a list of **metric names** that contain *keyword* (case-insensitive).

    Example:
        >>> search_metrics("net")
        ["net reserves", "net written premium reserve"]
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT name
            FROM   metrics
            WHERE  LOWER(name) LIKE '%' || LOWER(?) || '%'
            ORDER BY name;
            """,
            (keyword,),
        )
        return [row[0] for row in cur.fetchall()]


def get_metric_id(metric_name: str) -> int:
    """Translate a metric *name* into its internal numeric **ID**.

    Raises ``ValueError`` if the metric is unknown.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT id FROM metrics WHERE LOWER(name) = LOWER(?);", (metric_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found in database.")
        return int(row[0])


def get_reserve_amount(metric_id: int, year: int) -> float:
    """Retrieve the **amount** for the specified *metric_id* and *year*.

    Example:
        >>> metric_id = get_metric_id("net reserves")
        >>> get_reserve_amount(metric_id, 2011)
        480.2
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM   reserve_values
            WHERE  metric_id = ? AND year = ?
            LIMIT 1;
            """,
            (metric_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No reserve amount for metric_id={metric_id}, year={year}."
            )
        return float(row[0])


def calculate_ratio(numerator: float, denominator: float, decimals: int = 6) -> float:
    """Return *numerator* divided by *denominator*, rounded to *decimals* places.

    This is intentionally kept separate from percentage formatting so that an
    agent has to call at least two tools to obtain a human-readable result.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator ('denominator') cannot be zero.")
    return round(numerator / denominator, decimals)


def format_as_percentage(ratio: float, decimals: int = 1) -> str:
    """Convert a *ratio* (e.g., 0.439) into a percentage string ("43.9%")."""
    pct = round(ratio * 100, decimals)
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)

# ---- Supplementary / decoy toolset -----------------------------------------

def get_cedent_risk_rating(cedent_name: str) -> Optional[str]:
    """Return the latest risk rating recorded for *cedent_name* (if any)."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT risk_rating
            FROM   cedent_profiles
            WHERE  LOWER(cedent_name) = LOWER(?)
            LIMIT 1;
            """,
            (cedent_name,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_average_open_claims(metric_name: str, start_year: int, end_year: int) -> float:
    """Return the average number of *open* claims for the given metric over a
    year range (inclusive).  Purely informational – not needed for the target
    computation.
    """
    metric_id = get_metric_id(metric_name)
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT AVG(open_claims)
            FROM   claim_counts
            WHERE  metric_id = ? AND year BETWEEN ? AND ?;
            """,
            (metric_id, start_year, end_year),
        )
        row = cur.fetchone()
        if row[0] is None:
            raise ValueError("No claim count data for the specified input range.")
        return float(row[0])
