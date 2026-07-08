"""tools_augmented.py
Extended tool-set that operates on the augmented synthetic_finance.db
(created by synthetic_db_generator_augmented.py).

The overall design purposefully breaks the retrieval of the final number into
multiple independent steps so that an agent must chain tools together – e.g.:

1. Look-up the surrogate key IDs for fiscal year / category / action.
2. Feed those IDs into a fact-table query that returns the shares figure.
3. Repeat for both *beginning* and *end* balances of 2013.
4. Compute the percentage delta and format it for presentation.

Several ancillary tools are also provided as potential distractors – they look
useful to a naïve agent but are not required to answer the specific question.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

# -----------------------------------------------------------------------------
# Internal helpers
# -----------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic finance DB."""
    uri = f"file:{DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# Low-level ID lookup helpers – these deliberately surface the surrogate keys
# so that the agent must juggle opaque integer identifiers before obtaining
# the actual metric.
# -----------------------------------------------------------------------------

def get_fiscal_year_id(year_number: int) -> int:
    """Return the internal ID for *year_number* (e.g. 2013 -> 3)."""
    query = "SELECT id FROM fiscal_years WHERE year = ? LIMIT 1;"
    with _get_connection() as conn:
        cur = conn.execute(query, (year_number,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {year_number} not found in DB")
    return int(row[0])


def get_award_category_id(name: str) -> int:
    """Return the internal ID for an award *category* (exact match on name)."""
    query = "SELECT id FROM award_categories WHERE name = ? LIMIT 1;"
    with _get_connection() as conn:
        cur = conn.execute(query, (name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Award category '{name}' not found")
    return int(row[0])


def get_action_id(code: str) -> int:
    """Return the internal ID for an action code like 'beginning_of_year'."""
    query = "SELECT id FROM award_actions WHERE code = ? LIMIT 1;"
    with _get_connection() as conn:
        cur = conn.execute(query, (code,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Award action '{code}' not found")
    return int(row[0])


# -----------------------------------------------------------------------------
# Mid-level data retrieval – still ID-based so that an agent must combine both
# helper layers to get a human-level answer.
# -----------------------------------------------------------------------------

def get_award_shares_thousands(fiscal_year_id: int, category_id: int, action_id: int) -> float:
    """Return the *shares_thousands* metric from award_records for the
    combination of *IDs* provided.
    """
    query = (
        "SELECT shares_thousands FROM award_records "
        "WHERE fiscal_year_id = ? AND category_id = ? AND action_id = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (fiscal_year_id, category_id, action_id))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            "No award_records entry for fiscal_year_id=%s, category_id=%s, action_id=%s"
            % (fiscal_year_id, category_id, action_id)
        )
    return float(row[0])


# -----------------------------------------------------------------------------
# High-level convenience wrappers – optional but helpful. They internally chain
# the low-level tools; an agent may elect to call these (single-hop) *or* may
# attempt to solve the task the hard way by orchestrating the primitives.
# -----------------------------------------------------------------------------

action_aliases = {
    "beginning": "beginning_of_year",
    "end": "end_of_year",
}


def fetch_non_vested_shares(year: int, when: str) -> float:
    """Return the non-vested performance award balance (in thousands of shares)
    for *year* and *when* (either 'beginning' or 'end').
    """
    if when not in action_aliases:
        raise ValueError("Parameter 'when' must be 'beginning' or 'end'")

    fy_id = get_fiscal_year_id(year)
    cat_id = get_award_category_id("non-vested performance awards")
    act_id = get_action_id(action_aliases[when])
    return get_award_shares_thousands(fy_id, cat_id, act_id)


# -----------------------------------------------------------------------------
# Generic maths helpers – same as in the simple toolset.
# -----------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the signed percent change from *old_value* to *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing pct change")
    return (new_value - old_value) / abs(old_value) * 100.0


def format_as_percentage(pct: float, round_to: int = 0) -> str:
    """Pretty-print a percentage with explicit sign and optional rounding."""
    rounded = round(pct, round_to)
    sign = "" if rounded < 0 else "+" if rounded > 0 else ""
    value = int(rounded) if round_to == 0 else rounded
    return f"{sign}{value}%"


# -----------------------------------------------------------------------------
# Distractor utilities – *look* helpful but do not contribute to the answer.
# -----------------------------------------------------------------------------

def list_award_categories() -> List[str]:
    """Return all award category names available in the DB."""
    query = "SELECT name FROM award_categories ORDER BY name;"
    with _get_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [r[0] for r in rows]


def get_share_price_on(date_iso: str) -> float:
    """Return the share price for a given *calendar* date (ISO-8601)."""
    query = "SELECT share_price FROM share_price_history WHERE calendar_date = ? LIMIT 1;"
    with _get_connection() as conn:
        row = conn.execute(query, (date_iso,)).fetchone()
    if row is None:
        raise ValueError(f"No share-price data for {date_iso}")
    return float(row[0])
