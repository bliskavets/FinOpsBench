"""tools_augmented.py
Extended tool-set working against the *augmented* synthetic_finance.db that was
created by synthetic_db_generator_augmented.py.

Key design ideas
----------------
1.  Amounts are stored in the DB in *millions*.  Several helper tools are
    therefore provided so a chain of calls is needed to extract a figure in
    billions.
2.  The information is split across three tables (years, categories,
    commitment_amounts).  No direct SQL access is exposed.  Instead small,
    narrowly-scoped tools force the agent to combine them (multi-hop).
3.  A handful of extra / irrelevant tools are exposed to increase the chance
    of the agent following a wrong lead if it does not plan carefully.

All public functions contain a detailed docstring that will be visible to an
LLM-agent as the *tool description*.
"""

from __future__ import annotations

import random
import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)                                    |
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Run *query* with *params* and return the first row or None."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


# ---------------------------------------------------------------------------
# Public tool functions                                                      |
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all years that exist in the database, sorted ascending."""
    query = "SELECT year FROM years ORDER BY year;"
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        return [int(r[0]) for r in cur.execute(query)]


def list_commitment_categories() -> List[str]:
    """Return the names of all commitment categories that exist in the data.

    Example: ["Commercial", "Consumer", "Commercial Real Estate", ...]
    """
    query = "SELECT name FROM commitment_categories ORDER BY name;"
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        return [r[0] for r in cur.execute(query)]


def get_commitment_amount(year: int, category: str, amount_type: str) -> Tuple[float, str]:
    """Fetch *amount_type* (one of "gross", "participations", "net") for the
    specified *year* and *category*.

    Returns a tuple ``(amount, unit)``.  *amount* is a float, *unit* a string
    such as "millions".  No conversion is performed here – see
    convert_amount().
    """
    if amount_type not in {"gross", "participations", "net"}:
        raise ValueError("amount_type must be 'gross', 'participations' or 'net'")

    query = (
        "SELECT ca.amount_value, ca.unit "
        "FROM commitment_amounts ca "
        "JOIN commitment_categories cc ON cc.id = ca.category_id "
        "WHERE ca.year = ? AND cc.name = ? AND ca.amount_type = ?"
    )
    row = _fetch_one(query, (year, category, amount_type))
    if row is None:
        raise ValueError(f"No data for {category} – {amount_type} – {year}")
    return float(row[0]), row[1]


def convert_amount(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert *amount* from *from_unit* to *to_unit*.

    Supported units: "millions", "billions".
    """
    unit_map = {"millions": 1.0, "billions": 1_000.0}
    f = unit_map.get(from_unit)
    t = unit_map.get(to_unit)
    if f is None or t is None:
        raise ValueError("Unsupported unit. Valid units: millions, billions")
    return amount / (t / f)


def numeric_difference(value_new: float, value_old: float, precision: int = 1) -> float:
    """Return ``value_new - value_old`` rounded to *precision* decimal places."""
    return round(value_new - value_old, precision)

# ---------------------------------------------------------------------------
# Distractor helpers (public on purpose)                                     |
# ---------------------------------------------------------------------------

def get_random_financial_fact() -> str:
    """Return a random, irrelevant financial-sounding fact.
    This is a distractor tool that should not help in answering the main
    question but can mislead heuristic agents.
    """
    facts = [
        "The average duration of corporate bonds issued in 2007 was 6.1 years.",
        "Credit default swap spreads tightened by 12 bps in Q2 2006.",
        "In 2008, tier-1 capital ratios for regional banks averaged 9.3%.",
    ]
    return random.choice(facts)


def get_total_commitments_all_categories(year: int, amount_type: str = "net") -> Tuple[float, str]:
    """Return the sum of *amount_type* commitments across **all** categories
    for a given *year* (stored unit is returned as the second value).
    This looks tempting but is NOT needed for the target answer.
    """
    if amount_type not in {"gross", "participations", "net"}:
        raise ValueError("amount_type must be 'gross', 'participations' or 'net'")

    query = (
        "SELECT SUM(amount_value), unit "
        "FROM commitment_amounts "
        "WHERE year = ? AND amount_type = ? "
        "GROUP BY unit"
    )
    row = _fetch_one(query, (year, amount_type))
    if row is None:
        raise ValueError("No data found for the requested parameters")
    return float(row[0]), row[1]
