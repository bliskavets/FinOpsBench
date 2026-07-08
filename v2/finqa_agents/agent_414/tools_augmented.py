"""
Extended Tools for the Augmented Synthetic Finance Environment
=============================================================
These helper functions serve as the *only* interface an autonomous agent has to
interact with the underlying SQLite database produced by
`synthetic_db_generator_augmented.py`.

Design Philosophy
-----------------
1.  Abstraction Layer – Direct SQL access is **not** allowed.  All queries must
    flow through the curated API below.
2.  Multi-Hop Retrieval – The most useful information is exposed in granular
    pieces (IDs, totals, breakdowns) so that an agent needs several sequential
    calls to arrive at the final answer.
3.  Red Herrings – Some helpers intentionally surface numbers that *look* useful
    but do **not** correspond to the official disclosure totals.  An agent that
    fails to read the documentation carefully may be lured into an incorrect
    path.
"""

from typing import List, Tuple, Dict, Optional
import sqlite3

DB_PATH = "synthetic_finance.db"  # Path created by the augmented DB generator.

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent directly)
# ---------------------------------------------------------------------------


def _fetch_one(query: str, params: Tuple = ()) -> Optional[float]:
    """Utility to execute a query expected to return a single scalar."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools – available for the agent
# ---------------------------------------------------------------------------


def list_available_report_dates() -> List[str]:
    """
    Return all disclosure `report_date` strings present in the database, sorted
    in *descending* order (most recent first).
    """
    rows = _fetch_all(
        "SELECT report_date FROM disclosures ORDER BY report_date DESC;"
    )
    return [r[0] for r in rows]


def get_disclosure_id(report_date: str) -> int:
    """
    Translate a human-readable `report_date` ("YYYY-MM-DD") into an internal
    disclosure ID.  Raises if the date is unknown.
    """
    result = _fetch_one(
        "SELECT id FROM disclosures WHERE report_date = ?;", (report_date,)
    )
    if result is None:
        raise ValueError(f"No disclosure with date {report_date} found.")
    return int(result)


def list_available_categories() -> List[str]:
    """Return every derivative category name in the canonical table."""
    rows = _fetch_all("SELECT name FROM derivative_categories ORDER BY name;")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Get the internal ID for a given category name (case-sensitive)."""
    result = _fetch_one(
        "SELECT id FROM derivative_categories WHERE name = ?;", (category_name,)
    )
    if result is None:
        raise ValueError(f"Category '{category_name}' is not defined in the database.")
    return int(result)


def get_official_total_net_notional(disclosure_id: int) -> float:
    """
    Retrieve the *officially reported* total net notional value (in millions
    USD) for a given disclosure.  This number comes from the company filing and
    may **not** equal the sum of all category breakdowns.
    """
    result = _fetch_one(
        "SELECT total_net_notional FROM derivative_totals WHERE disclosure_id = ?;",
        (disclosure_id,),
    )
    if result is None:
        raise ValueError(
            f"No total_net_notional entry found for disclosure_id {disclosure_id}."
        )
    return float(result)


def get_category_notional(disclosure_id: int, category_id: int) -> float:
    """
    Return the notional value (in millions USD) for a specific (disclosure,
    category) pair.
    """
    result = _fetch_one(
        """
        SELECT notional_value
        FROM derivative_notional
        WHERE disclosure_id = ? AND category_id = ?;
        """,
        (disclosure_id, category_id),
    )
    if result is None:
        raise ValueError(
            f"No notional found for disclosure {disclosure_id} and category {category_id}."
        )
    return float(result)

# ---------------------------------------------------------------------------
# Supplementary / potentially misleading helpers ----------------------------
# ---------------------------------------------------------------------------


def compute_sum_of_all_category_notionals(disclosure_id: int) -> float:
    """
    Return the arithmetic sum of *all* notional values across every category
    for the given disclosure.  For some disclosures this **differs** from the
    officially reported total because management may exclude certain hedges in
    their figure.  Agents should prefer `get_official_total_net_notional()` if
    they need the value that ties back to the filing.
    """
    result = _fetch_one(
        """
        SELECT SUM(notional_value)
        FROM derivative_notional
        WHERE disclosure_id = ?;
        """,
        (disclosure_id,),
    )
    # SQLite SUM() returns None if there are zero rows; treat that as 0.0.
    return 0.0 if result is None else float(result)


def get_energy_notional(report_date: str) -> float:
    """
    Convenience wrapper that directly returns the *Energy* category notional for
    the supplied report date.  This mirrors the multi-hop functions but
    hard-codes the category lookup.  It is **not** required to solve the target
    question yet may entice shortcuts.
    """
    disclosure_id = get_disclosure_id(report_date)
    category_id = get_category_id("Energy")
    return get_category_notional(disclosure_id, category_id)
