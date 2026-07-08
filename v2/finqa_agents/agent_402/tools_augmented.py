"""
Collection of high-level helper functions ("tools") that an autonomous
agent can call in order to solve accounting / finance questions on top of
our *augmented* synthetic database (see `synthetic_db_generator_augmented.py`).

The design philosophy is two-fold:
1. Offer the minimal set of abstractions that makes the sought answer
   reachable in *several* hops (avoiding a one-shot shortcut).
2. Provide additional, plausible but ultimately irrelevant helpers so that
   tool selection itself becomes part of the challenge for the agent.

Under no circumstance is raw SQL exposed to the agent – every helper below
implements a very specific, read-only query.
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # must match the path used by the DB generator

############################
# Internal helper routines #
############################

def _fetchall(query: str, params: Tuple = tuple()) -> List[Tuple]:
    """Run the given SQL query with parameters and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows


def _fetchone(query: str, params: Tuple) -> Optional[Tuple]:
    """Run the query and return the first row (or None)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row

###############
# Core tools  #
###############

def list_all_metric_ids() -> List[int]:
    """Return the numerical identifiers of **all** accounting metrics stored."""
    rows = _fetchall("SELECT id FROM metrics ORDER BY id;")
    return [r[0] for r in rows]


def get_metric_name(metric_id: int) -> str:
    """Translate a metric identifier into its canonical *name*.

    Example: metric_id → "changes_in_assets_liabilities_net"
    """
    row = _fetchone("SELECT name FROM metrics WHERE id = ?;", (metric_id,))
    if row is None:
        raise ValueError(f"Metric id {metric_id} does not exist in DB.")
    return row[0]


def get_metric_description(metric_id: int) -> str:
    """Return the textual description associated with a metric id."""
    row = _fetchone("SELECT description FROM metrics WHERE id = ?;", (metric_id,))
    if row is None:
        raise ValueError(f"Metric id {metric_id} not found.")
    return row[0]


def search_metric_ids_by_keywords(keywords: List[str]) -> List[int]:
    """Search metric *names* that contain **all** supplied keywords.

    Case-insensitive search performed on the *name* field.
    Returns the corresponding metric ids.
    """
    if not keywords:
        return []

    # Build dynamic SQL with repeated LIKE clauses joined by AND
    like_clauses = " AND ".join(["LOWER(name) LIKE ?" for _ in keywords])
    params = tuple([f"%{kw.lower()}%" for kw in keywords])
    query = f"SELECT id FROM metrics WHERE {like_clauses};"
    rows = _fetchall(query, params)
    return [r[0] for r in rows]


def get_years_available(metric_id: int) -> List[int]:
    """Return the list of fiscal years for which we have a value for the metric."""
    rows = _fetchall(
        "SELECT year FROM metric_values WHERE metric_id = ? ORDER BY year DESC;",
        (metric_id,),
    )
    return [r[0] for r in rows]


def get_metric_value(metric_id: int, year: int) -> float:
    """Fetch the numeric amount (millions USD) for the metric/year pair."""
    row = _fetchone(
        "SELECT amount_million FROM metric_values WHERE metric_id = ? AND year = ?;",
        (metric_id, year),
    )
    if row is None:
        raise ValueError(f"Metric id {metric_id} has no value for year {year}.")
    return float(row[0])


def compute_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Utility to compute a *rounded* ratio following financial conventions."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – ratio undefined.")
    return round(numerator / denominator + 1e-8, decimals)

#########################################
# Additional / distracting helper tools #
#########################################

def list_all_divisions() -> List[str]:
    """Return the business divisions defined in the database (noise)."""
    rows = _fetchall("SELECT name FROM divisions ORDER BY name;")
    return [r[0] for r in rows]


def get_division_metric_value(division_name: str, metric_name: str, year: int) -> float:
    """Retrieve *division-level* numbers (almost certainly irrelevant)."""
    row = _fetchone(
        """
        SELECT dmv.amount_million
        FROM division_metric_values dmv
        JOIN divisions d  ON d.id  = dmv.division_id
        JOIN metrics   m  ON m.id  = dmv.metric_id
        WHERE LOWER(d.name) = LOWER(?)
          AND LOWER(m.name) = LOWER(?)
          AND dmv.year      = ?;
        """,
        (division_name, metric_name, year),
    )
    if row is None:
        raise ValueError("No such combination of division / metric / year.")
    return float(row[0])


def list_glossary_terms() -> List[str]:
    """Return the list of glossary terms (textual distraction)."""
    rows = _fetchall("SELECT term FROM glossary ORDER BY term;")
    return [r[0] for r in rows]


def get_currency_rate(year: int, currency_code: str) -> float:
    """Return the USD exchange rate for a currency – irrelevant to the task."""
    row = _fetchone(
        "SELECT usd_rate FROM currency_rates WHERE year = ? AND currency_code = ?;",
        (year, currency_code.upper()),
    )
    if row is None:
        raise ValueError("Rate not found for given year / currency code.")
    return float(row[0])
