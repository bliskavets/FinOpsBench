"""Augmented set of tools that operate on the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

The functions below purposely expose **small, composable abstractions** so
that an agent must chain several calls (multiple hops) to reach the final
answer.  A handful of convenience / distractor tools are also provided that
*could* lead the agent astray if picked without careful reading of the
scenario (e.g., company-wide versus segment-level aggregates).

All tools must be imported and then called from normal Python.  They are
*not* designed to expose raw SQL to the agent.
"""
from __future__ import annotations

import os
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT intended for direct agent use)                       |
# ---------------------------------------------------------------------------
_DB_PATH = Path(os.getenv("SYNTHETIC_FIN_DB", "synthetic_finance.db")).resolve()


def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection to the augmented DB."""

    uri = f"file:{_DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# Helper to fetch single value ------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Tuple | None:
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


# ---------------------------------------------------------------------------
# Publicly exposed TOOLS                                                     |
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def list_companies() -> List[str]:
    """Return the list of all company names present in the database."""
    with _get_connection() as conn:
        rows = conn.execute("SELECT name FROM companies ORDER BY name COLLATE NOCASE").fetchall()
    return [r[0] for r in rows]


@lru_cache(maxsize=None)
def list_company_segments(company: str) -> List[str]:
    """Return the segment names that belong to *company*."""
    query = (
        "SELECT s.name "
        "FROM segments s JOIN companies c ON s.company_id = c.id "
        "WHERE LOWER(c.name) = LOWER(?) "
        "ORDER BY s.name COLLATE NOCASE"
    )
    with _get_connection() as conn:
        rows = conn.execute(query, (company,)).fetchall()
    return [r[0] for r in rows]


@lru_cache(maxsize=None)
def list_years_for_company_segment(company: str, segment: str) -> List[int]:
    """List the years for which the specified (company, segment) has data."""
    query = (
        "SELECT DISTINCT y.year "
        "FROM segment_financials sf "
        " JOIN segments s ON sf.segment_id = s.id "
        " JOIN companies c ON s.company_id = c.id "
        " JOIN years y ON sf.year_id = y.id "
        "WHERE LOWER(c.name) = LOWER(?) AND LOWER(s.name) = LOWER(?) "
        "ORDER BY y.year"
    )
    with _get_connection() as conn:
        rows = conn.execute(query, (company, segment)).fetchall()
    return [r[0] for r in rows]


@lru_cache(maxsize=None)
def list_available_metrics(company: str, segment: str, year: int) -> List[str]:
    """Return the metric names available for (company, segment, year)."""
    query = (
        "SELECT DISTINCT m.name "
        "FROM segment_financials sf "
        " JOIN segments s  ON sf.segment_id = s.id "
        " JOIN companies c ON s.company_id = c.id "
        " JOIN years y     ON sf.year_id = y.id "
        " JOIN metrics m   ON sf.metric_id = m.id "
        "WHERE LOWER(c.name)=LOWER(?) AND LOWER(s.name)=LOWER(?) AND y.year=? "
        "ORDER BY m.name COLLATE NOCASE"
    )
    with _get_connection() as conn:
        rows = conn.execute(query, (company, segment, year)).fetchall()
    return [r[0] for r in rows]


@lru_cache(maxsize=None)
def get_segment_metric_amount(company: str, segment: str, year: int, metric: str) -> float:
    """Return the *amount* (in millions) for the specified (company, segment, year, metric).

    Raises KeyError if no such record exists.  This is the *core* retrieval
    tool an agent will ultimately need to call.
    """
    query = (
        "SELECT sf.amount_millions "
        "FROM segment_financials sf "
        " JOIN segments s  ON sf.segment_id = s.id "
        " JOIN companies c ON s.company_id = c.id "
        " JOIN years y     ON sf.year_id = y.id "
        " JOIN metrics m   ON sf.metric_id = m.id "
        "WHERE LOWER(c.name)=LOWER(?) AND LOWER(s.name)=LOWER(?) AND y.year=? "
        "  AND LOWER(m.name)=LOWER(?) "
        "LIMIT 1"
    )
    row = _fetch_one(query, (company, segment, year, metric))
    if row is None:
        raise KeyError(
            f"No entry for metric '{metric}' under segment '{segment}' of company "
            f"'{company}' in {year}."
        )
    return float(row[0])


# ----------------------- Convenience / distractor tools ---------------------

def describe_metric(metric: str) -> str:
    """Return a short textual description of the *metric* (no numbers)."""
    return (
        f"'{metric.title()}' represents the value the company attributes to {metric.lower()} "
        "for a given organisational unit and year as disclosed in its financial filings."
    )


def get_company_wide_metric_amount(company: str, year: int, metric: str) -> float:
    """Return *metric* summed across **all segments** for *company* in *year*.

    WARNING to the agent: the result may differ from any single segment's
    metric value – choose wisely depending on the question.
    """
    query = (
        "SELECT SUM(sf.amount_millions) "
        "FROM segment_financials sf "
        " JOIN segments s  ON sf.segment_id = s.id "
        " JOIN companies c ON s.company_id = c.id "
        " JOIN years y     ON sf.year_id = y.id "
        " JOIN metrics m   ON sf.metric_id = m.id "
        "WHERE LOWER(c.name)=LOWER(?) AND y.year=? AND LOWER(m.name)=LOWER(?)"
    )
    row = _fetch_one(query, (company, year, metric))
    if row is None or row[0] is None:
        raise KeyError(f"Metric '{metric}' not found at company-wide level for {company} in {year}.")
    return float(row[0])


# ----------------------------- __all__ --------------------------------------

__all__ = [
    "list_companies",
    "list_company_segments",
    "list_years_for_company_segment",
    "list_available_metrics",
    "get_segment_metric_amount",
    "describe_metric",
    "get_company_wide_metric_amount",
]