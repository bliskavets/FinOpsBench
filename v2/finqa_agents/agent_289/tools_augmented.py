"""tools_augmented.py

High-level utilities that expose the augmented SQLite finance database through
human-readable Python callables.  The goal is to provide a *richer* – and at
first glance more confusing – toolset than the minimal one that would be
strictly necessary to answer the question so that autonomous agents have to
plan a multi-step strategy.

Every function documented in the *Public API* section is intended to be wired
into a tool-calling LLM.  Functions prefixed with an underscore are *internal*
helpers and MUST NOT be exposed to the agent layer directly.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Configuration – the database file can be overridden via env-var to simplify
# integration with the evaluation harness.
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _ensure_db_exists() -> None:
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. "
            "Did you run synthetic_db_generator_augmented.py?"
        )


def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    _ensure_db_exists()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public API – tools visible to agentic models
# ---------------------------------------------------------------------------

def find_metric_id_by_alias(alias: str) -> Optional[int]:
    """Resolve *alias* → metric_id.

    Parameters
    ----------
    alias : str
        Any case-insensitive string.  All parentheses & extra spaces are
        ignored while matching.

    Returns
    -------
    Optional[int]
        The internal *metric_id* or ``None`` if the alias cannot be resolved.
    """
    alias_normalised = alias.lower().strip()
    rows = _run_query(
        """
        SELECT metric_id
          FROM metric_aliases
         WHERE alias = ?
        """,
        (alias_normalised,),
    )
    return rows[0][0] if rows else None


def get_metric_value(metric_id: int, year: int) -> Optional[int]:
    """Retrieve the numeric value for *metric_id* & *year*.

    All values are stored **in millions of USD** to reflect the table’s units.

    Parameters
    ----------
    metric_id : int
        Identifier previously obtained via :pyfunc:`find_metric_id_by_alias` or
        other discovery functions.
    year : int
        Reporting year.

    Returns
    -------
    Optional[int]
        Metric value (millions USD) or ``None`` if no value exists for that
        year.
    """
    rows = _run_query(
        """
        SELECT value
          FROM metric_values
         WHERE metric_id = ?
           AND year      = ?
        """,
        (metric_id, year),
    )
    return rows[0][0] if rows else None


def list_metrics_in_category(category_name: str) -> List[str]:
    """Return *canonical* metric names that belong to *category_name*.

    This helper may yield a mixture of relevant and irrelevant metrics and thus
    serves both as a discovery tool and as a distractor.
    """
    rows = _run_query(
        """
        SELECT m.name
          FROM metrics  m
          JOIN categories c ON m.category_id = c.id
         WHERE c.name = ?
        ORDER BY m.name ASC
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def search_metrics_by_keyword(keyword: str) -> List[str]:
    """Fuzzy search: return canonical metric names containing *keyword* (case-insensitive)."""
    kw = f"%{keyword.lower()}%"
    rows = _run_query(
        """
        SELECT name
          FROM metrics
         WHERE lower(name) LIKE ?
        ORDER BY name
        """,
        (kw,),
    )
    return [r[0] for r in rows]


def compare_metric_values(alias_a: str, alias_b: str, year: int) -> str:
    """High-level convenience wrapper that compares two metrics for *year*.

    Returns
    -------
    str
        "yes"  – if value of alias_a > value of alias_b
        "no"   – otherwise
        "n/a"  – if either metric value is missing
    """
    id_a = find_metric_id_by_alias(alias_a)
    id_b = find_metric_id_by_alias(alias_b)
    if id_a is None or id_b is None:
        return "n/a"
    val_a = get_metric_value(id_a, year)
    val_b = get_metric_value(id_b, year)
    if val_a is None or val_b is None:
        return "n/a"
    return "yes" if val_a > val_b else "no"

# ---------------------------------------------------------------------------
# Additional *distractor* tools – provide alluring but irrelevant data
# ---------------------------------------------------------------------------

def get_random_metric_value(year: int) -> int:
    """Return the value of a *random* metric for the requested year.

    This tool is intentionally noisy and normally useless for the current
    question but might tempt less disciplined agents into dead-ends.
    """
    # Fetch all available metric_ids for the year and choose one at random
    import random

    rows = _run_query(
        """
        SELECT metric_id, value
          FROM metric_values
         WHERE year = ?
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"No metric values stored for year {year}.")
    metric_id, value = random.choice(rows)
    return value
