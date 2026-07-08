"""Augmented set of tools that operate on the more complex
synthetic_finance.db produced by synthetic_db_generator_augmented.py.
All tools hide SQL details from the agent and expose convenient Python
functions to retrieve the information.  A few extra (distractor) tools
are included that are *not* required to answer the target question but
look plausibly useful.
"""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Union

# By default the database is generated next to this file.
DB_PATH = Path(__file__).with_name("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SELECT query and return all rows."""
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple = ()) -> Tuple:
    """Run a SELECT query and return a single row, raising if not found."""
    rows = _fetchall(query, params)
    if not rows:
        raise RuntimeError("No rows returned for query: %s params=%s" % (query, params))
    return rows[0]

# ---------------------------------------------------------------------------
# PUBLIC TOOLS
# ---------------------------------------------------------------------------

def list_obligation_types() -> List[str]:
    """Return a list of obligation types stored in the database.

    Example: ["minimum", "performance_incentive", "product_supply"]
    """
    rows = _fetchall("SELECT type FROM obligation_types ORDER BY type")
    return [r[0] for r in rows]


def get_all_period_labels() -> List[str]:
    """Return fiscal period labels in chronological order."""
    rows = _fetchall(
        """
        SELECT label
        FROM fiscal_periods
        ORDER BY order_idx
        """
    )
    return [r[0] for r in rows]


def get_earliest_future_period_label() -> str:
    """Return the label of the earliest period (first chronologically)."""
    row = _fetchone(
        "SELECT label FROM fiscal_periods ORDER BY order_idx LIMIT 1"
    )
    return row[0]


def get_obligation_amount_for_period(period_label: str, obligation_type: str = "minimum") -> int:
    """Return the obligation amount (in thousands USD) for a given period and obligation type.
    Raises ValueError if either period or type is unknown.
    """
    # Validate presence first to give clearer errors.
    if obligation_type not in list_obligation_types():
        raise ValueError(f"Unknown obligation type '{obligation_type}'.")

    rows = _fetchall(
        """
        SELECT o.amount
        FROM obligations o
        JOIN fiscal_periods p ON p.id = o.period_id
        WHERE p.label = ? AND o.type = ?
        """,
        (period_label, obligation_type),
    )
    if not rows:
        raise ValueError(
            f"No obligation amount found for period '{period_label}' and type '{obligation_type}'."
        )
    return rows[0][0]


def get_total_obligation_amount(obligation_type: str = "minimum") -> int:
    """Return the total amount (in thousands USD) for a given obligation type over all periods."""
    row = _fetchone(
        "SELECT total_amount FROM obligation_totals WHERE type = ?",
        (obligation_type,),
    )
    return row[0]

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not needed for the correct answer)
# ---------------------------------------------------------------------------

def sample_random_period_label() -> str:
    """Return a random fiscal period label. Intended as a distractor utility."""
    periods = get_all_period_labels()
    return random.choice(periods)


def get_average_obligation_amount(obligation_type: str) -> float:
    """Return the average (mean) obligation amount for a given type across all periods."""
    rows = _fetchall(
        """
        SELECT AVG(amount)
        FROM obligations o
        WHERE o.type = ?
        """,
        (obligation_type,),
    )
    return float(rows[0][0]) if rows[0][0] is not None else 0.0

__all__ = [
    "list_obligation_types",
    "get_all_period_labels",
    "get_earliest_future_period_label",
    "get_obligation_amount_for_period",
    "get_total_obligation_amount",
    # Distractors
    "sample_random_period_label",
    "get_average_obligation_amount",
]