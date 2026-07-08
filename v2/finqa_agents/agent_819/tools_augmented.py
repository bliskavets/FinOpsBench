"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~
Augmented set of tools that operate on the richer synthetic database
created by *synthetic_db_generator_augmented.py*.

The new toolbox purposely forces multi-step reasoning: interest-income values
are stored *per segment and year* so that an agent must
1) discover the available years, 2) enumerate the segments inside each year,
3) pull the per-segment figures and 4) aggregate them to obtain the yearly
and finally the multi-year totals.

A handful of distractor helpers exposing unrelated metrics are also provided
so that the agent must correctly decide which tools are relevant.
"""

from __future__ import annotations

import sqlite3
from typing import List, Union, Any

# ---------------------------------------------------------------------------
#                              CONFIGURATION
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # Default location – same for all scripts

# ---------------------------------------------------------------------------
#                            INTERNAL UTILITIES
# ---------------------------------------------------------------------------

def _run_select(query: str, params: Union[tuple, list] | tuple = ()) -> List[tuple]:
    """Low-level helper that executes *query* in read-only mode and returns
    all fetched rows.  Connections are opened & closed on every call to keep
    things simple and stateless from the caller’s perspective.
    """

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
#                                   TOOLS
# ---------------------------------------------------------------------------

# --- Core tools (needed to solve the task) ----------------------------------

def list_all_years_with_interest_income() -> List[int]:
    """Return *all distinct years* for which segment-level interest-income data
    exist, ordered ascending.
    """

    rows = _run_select(
        "SELECT DISTINCT year FROM segment_interest_income ORDER BY year ASC"
    )
    return [int(r[0]) for r in rows]


def list_segments_for_year(year: int) -> List[str]:
    """Return the list of segments that contain interest-income data for the
    specified *year* (e.g. ["Consumer", "Enterprise", ...]).
    """

    rows = _run_select(
        "SELECT segment FROM segment_interest_income WHERE year = ? ORDER BY segment ASC",
        (year,),
    )
    return [str(r[0]) for r in rows]


def get_interest_income_amount(year: int, segment: str) -> float:
    """Return the *interest-income amount* (in millions) for the given
    combination of *year* and *segment*.
    """

    rows = _run_select(
        "SELECT amount FROM segment_interest_income WHERE year = ? AND segment = ?",
        (year, segment),
    )
    if not rows:
        raise ValueError(f"No interest-income data for year={year}, segment={segment}.")
    return float(rows[0][0])


def sum_numbers(numbers: List[float]) -> float:
    """Return the arithmetic sum of *numbers* as float.  (Thin wrapper kept for
    symmetry with the basic environment.)"""

    return float(sum(numbers))

# --- Distractor / supplementary tools ---------------------------------------


def list_available_metrics_for_year_segment(year: int, segment: str) -> List[str]:
    """Return all metric names stored in *segment_metrics* for the specified
    (year, segment).  Useful but **not** required for the target question.
    """

    rows = _run_select(
        "SELECT metric FROM segment_metrics WHERE year = ? AND segment = ? ORDER BY metric ASC",
        (year, segment),
    )
    return [str(r[0]) for r in rows]


def get_segment_metric(year: int, segment: str, metric: str) -> float:
    """Return the amount for an arbitrary *metric* within *segment_metrics*.
    Added mainly as a potential distraction.
    """

    rows = _run_select(
        "SELECT amount FROM segment_metrics WHERE year = ? AND segment = ? AND metric = ?",
        (year, segment, metric),
    )
    if not rows:
        raise ValueError(
            f"Metric '{metric}' not found for year={year}, segment={segment}."
        )
    return float(rows[0][0])


def get_company_metric(year: int, metric: str) -> float:
    """Return a company-level *metric* from *other_financial_metrics* (pure noise
    with regard to the main task).
    """

    rows = _run_select(
        "SELECT amount FROM other_financial_metrics WHERE year = ? AND metric = ?",
        (year, metric),
    )
    if not rows:
        raise ValueError(f"Company-level metric '{metric}' not found for year {year}.")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
#  A minimal __all__ to make explicit what should be imported by agent code
# ---------------------------------------------------------------------------

__all__ = [
    # Core
    "list_all_years_with_interest_income",
    "list_segments_for_year",
    "get_interest_income_amount",
    "sum_numbers",
    # Distractors
    "list_available_metrics_for_year_segment",
    "get_segment_metric",
    "get_company_metric",
]
