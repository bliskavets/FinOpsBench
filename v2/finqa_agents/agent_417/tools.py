"""Tools for retrieving financial metrics from the synthetic SQLite
   database generated in `synthetic_db_generator.py`.
Each tool hides the underlying SQL and exposes only the information that is
useful for an agent to answer questions about the data set.

IMPORTANT:  All functions are meant to be used as *tools* by an agentic
reasoning framework.  They do not expose raw SQL; instead, they provide small
and well-scoped capabilities that can be chained together.

The database is expected to live in the same directory as this file (default
name: `synthetic_finance.db`).  If you want to point to a different file,
set the environment variable `SYNTHETIC_FIN_DB` to a custom path **before**
importing this module.
"""
from __future__ import annotations

import os
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Dict, List

# ---------------------------------------------------------------------------
# Internal helpers (NOT intended to be used by the agent directly)
# ---------------------------------------------------------------------------

_DB_PATH = Path(os.getenv("SYNTHETIC_FIN_DB", "synthetic_finance.db")).resolve()


def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a read-only SQLite connection to the synthetic finance DB."""

    # The immutable=1 query parameter opens the DB in read-only mode on modern
    # SQLite builds.  It is safe to omit if unsupported.
    uri = f"file:{_DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def list_financial_metrics(year: int) -> List[str]:
    """Return a list of metric names that exist for the specified *year*.

    Example:
        >>> list_financial_metrics(2017)
        ["net revenue", "nuclear fuel expenses"]
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT metric
            FROM financial_metrics
            WHERE year = ?
            ORDER BY metric COLLATE NOCASE;
            """,
            (year,),
        )
        rows = cur.fetchall()

    return [r[0] for r in rows]


@lru_cache(maxsize=None)
def get_financial_metric_amount(year: int, metric: str) -> float:
    """Return the *amount* (in millions) corresponding to *metric* for *year*.

    If the (year, metric) pair does not exist, a `KeyError` is raised.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM financial_metrics
            WHERE year = ? AND LOWER(metric) = LOWER(?)
            LIMIT 1;
            """,
            (year, metric),
        )
        row = cur.fetchone()

    if row is None:
        raise KeyError(f"Metric '{metric}' for year {year} not found in database.")

    return float(row[0])


def describe_financial_metric(year: int, metric: str) -> str:
    """Give a short textual description of a metric for a given year.

    This tool intentionally returns *only* a synthesised description—not the
    numeric value—forcing an agent to make an additional hop if it needs to
    obtain the actual number via `get_financial_metric_amount`.
    """
    available = list_financial_metrics(year)
    if metric.lower() not in [m.lower() for m in available]:
        return (
            f"The metric '{metric}' is not recorded for {year}. "
            "Check the list of available metrics first."
        )

    # Provide a generic description.  Real-world systems could store richer
    # metadata, but here we just return a templated string.
    return f"{metric.title()} as captured in the regulatory filings for {year}."


__all__ = [
    "list_financial_metrics",
    "get_financial_metric_amount",
    "describe_financial_metric",
]
