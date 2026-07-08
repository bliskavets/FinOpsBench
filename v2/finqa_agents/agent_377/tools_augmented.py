import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""tools_augmented.py – Step-6
================================
A richer toolset that sits on top of the **augmented** synthetic database
(`synthetic_finance.db`).  The aim is to expose functionality that is *sufficient*
for an agent to solve the task **but** not so direct that the answer can be
retrieved in a single call.  The agent must chain several tools together.

We therefore provide a handful of granular helpers that operate on the database
schema created in *synthetic_db_generator_augmented.py*:

Schema reminder
---------------
1. award_types(id, name)
2. award_intrinsic_values(type_id, vesting_year, intrinsic_value_bln)

Tool taxonomy
-------------
• Discovery tools – help the agent explore what data exists (e.g. the universe
  of award types, the years available for a specific award type).
• Retrieval tools – return individual facts (e.g. a single intrinsic value for
  a given type & year).
• Convenience tools – perform light aggregation but *only* once the correct
  parameters are known.

We *also* sprinkle in a few **distractor** helpers that look useful but return
irrelevant (yet plausible) data to tempt naïve strategies.
"""

# ---------------------------------------------------------------------------
# Low-level, read-only connection helper (private)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_conn():
    """Return a *read-only* SQLite connection to the augmented DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at {_DB_PATH}. Have you run the generator?"
        )
    # immutable=1 → read-only safeguarding
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# 1️⃣  Discovery tools
# ---------------------------------------------------------------------------

def list_award_types() -> List[str]:
    """Return all equity-compensation *award type* names recognised by the DB
    (sorted alphabetically).  Example return value: `['incentive_and_restricted_units',
    'performance_shares', 'stock_options']`."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM award_types ORDER BY name ASC;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def list_years_for_award_type(award_type_name: str) -> List[int]:
    """For a given *award type* (case-insensitive match), return a list of years
    for which an *intrinsic value* disclosure exists (sorted descending)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ai.vesting_year
        FROM award_intrinsic_values AS ai
        JOIN award_types           AS t  ON t.id = ai.type_id
        WHERE LOWER(t.name) = LOWER(?)
        ORDER BY ai.vesting_year DESC;
        """,
        (award_type_name,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    if not years:
        raise ValueError(f"No intrinsic-value years found for award type '{award_type_name}'.")
    return years


# ---------------------------------------------------------------------------
# 2️⃣  Retrieval tools
# ---------------------------------------------------------------------------

def get_intrinsic_value_bln(award_type_name: str, year: int) -> float:
    """Return the *intrinsic value* (in **billions** of USD) for the supplied
    `(award_type_name, year)` pair."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ai.intrinsic_value_bln
        FROM award_intrinsic_values AS ai
        JOIN award_types           AS t ON t.id = ai.type_id
        WHERE LOWER(t.name) = LOWER(?) AND ai.vesting_year = ?;
        """,
        (award_type_name, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No intrinsic-value record for award type '{award_type_name}' in year {year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# 3️⃣  Convenience / aggregation tools (optional shortcuts)
# ---------------------------------------------------------------------------

def sum_intrinsic_values_bln(award_type_name: str, years: List[int]) -> float:
    """Return the *sum* of intrinsic values (billions) across a collection of
    *years* for the specified award type."""
    total = 0.0
    for yr in years:
        total += get_intrinsic_value_bln(award_type_name, yr)
    return total


# ---------------------------------------------------------------------------
# 4️⃣  Distractor helpers – plausible but irrelevant
# ---------------------------------------------------------------------------

def get_intrinsic_value_mln(award_type_name: str, year: int) -> float:
    """Same as `get_intrinsic_value_bln` but returns the figure converted to
    *millions* of USD.  Beware: mixing units can lead to incorrect totals!"""
    return get_intrinsic_value_bln(award_type_name, year) * 1_000


def list_years_for_stock_options() -> List[int]:
    """Convenience helper that *only* lists the years available for the
    'stock_options' award type.  Provided mainly as a temptation for agents
    that overly rely on tool names instead of reading the question.«"""
    return list_years_for_award_type("stock_options")
