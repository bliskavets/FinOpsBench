import sqlite3
from typing import List, Tuple

"""
This module exposes a richer set of **tools** for the agent to query the
augmented synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

Every public function in this file is intended to be callable by a language
agent.  The functions purposefully provide *business-level* abstractions and
prevent the agent from issuing raw SQL so that it must rely on a combination
of tool calls to solve the task.

The set contains both helpful and distractor tools – an agent has to decide
which calls are actually relevant for computing the final answer.
"""

DB_PATH = "synthetic_finance.db"  # default file name created by the generator

# ---------------------------------------------------------------------------
# Internal helper – **not** exposed to the agent.
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:  # pragma: no cover
    """Run the SQL and return all rows (read-only, short-lived connection)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# TOOLS – these functions are visible to the agent.
# ---------------------------------------------------------------------------

def list_available_snapshot_dates() -> List[str]:
    """Return every accounting snapshot date that exists in the database."""
    rows = _fetchall(
        "SELECT snapshot_date FROM commitment_snapshots ORDER BY snapshot_date ASC"
    )
    return [r[0] for r in rows]


def list_regions() -> List[str]:
    """Return the region *codes* that are recognised by the system (e.g. "US")."""
    rows = _fetchall("SELECT region_code FROM regions ORDER BY region_code")
    return [r[0] for r in rows]


def describe_region(region_code: str) -> str:
    """Return the human-readable name for a region code (debug/exploration)."""
    rows = _fetchall(
        "SELECT region_name FROM regions WHERE region_code = ?", (region_code,)
    )
    return rows[0][0] if rows else ""


def list_commitment_categories() -> List[str]:
    """Return *all* commitment category names registered in the system."""
    rows = _fetchall(
        "SELECT name FROM commitment_categories ORDER BY name COLLATE NOCASE ASC"
    )
    return [r[0] for r in rows]


def list_categories_for_snapshot(date: str) -> List[str]:
    """Return the set of commitment categories that have *any* data for the given date."""
    rows = _fetchall(
        """
        SELECT DISTINCT cc.name
        FROM commitment_amounts ca
        JOIN commitment_snapshots  s  ON ca.snapshot_id = s.id
        JOIN commitment_categories cc ON ca.category_id = cc.id
        WHERE s.snapshot_date = ?
        ORDER BY cc.name COLLATE NOCASE ASC
        """,
        (date,),
    )
    return [r[0] for r in rows]


def get_commitment_amount_millions(date: str, category: str, region_code: str) -> int:
    """Return the *amount in USD millions* for the given (date, category, region)."""
    rows = _fetchall(
        """
        SELECT ca.amount_millions
        FROM commitment_amounts ca
        JOIN commitment_snapshots  s  ON ca.snapshot_id = s.id
        JOIN commitment_categories cc ON ca.category_id = cc.id
        WHERE s.snapshot_date = ? AND cc.name = ? AND ca.region_code = ?
        """,
        (date, category, region_code),
    )
    return rows[0][0] if rows else 0


def get_region_total_for_snapshot(date: str, region_code: str) -> int:
    """Return the *aggregate* amount (USD millions) across *all* categories for the chosen date & region.

    NOTE: This includes every category that exists for the snapshot, including
    those that may not be relevant to a particular analytical objective.  An
    agent that indiscriminately uses this helper might arrive at an incorrect
    conclusion if the analysis should be limited to a specific subset of
    categories.
    """
    rows = _fetchall(
        """
        SELECT SUM(ca.amount_millions)
        FROM commitment_amounts ca
        JOIN commitment_snapshots s ON ca.snapshot_id = s.id
        WHERE s.snapshot_date = ? AND ca.region_code = ?
        """,
        (date, region_code),
    )
    val = rows[0][0]
    return int(val) if val is not None else 0


# A tiny convenience routine that might trick an agent into an unnecessary hop
# if used naïvely.

def category_exists(category_name: str) -> bool:
    """Return True iff the supplied commitment category is recognised."""
    rows = _fetchall(
        "SELECT 1 FROM commitment_categories WHERE name = ? LIMIT 1", (category_name,)
    )
    return bool(rows)
