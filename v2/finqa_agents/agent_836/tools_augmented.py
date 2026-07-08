import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – obtain a *read-only* SQLite connection
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[Path] = None):
    """Return a read-only SQLite connection to the augmented finance DB."""
    if db_path is None:
        db_path = DB_PATH
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tools exposed to an agent
# ---------------------------------------------------------------------------
# NOTE:
#   – Each tool is intentionally tiny & single-purpose so that an agent must
#     chain several of them (multi-hop reasoning) to obtain the information
#     required for the final answer.
#   – No tool provides unrestricted SQL access.
# ---------------------------------------------------------------------------

def resolve_rate_alias(alias: str) -> str:
    """Translate an *alias* (human wording) into the canonical `rate_type`.

    Example
    -------
    >>> resolve_rate_alias("risk-free interest rate")
    'risk_free'
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT canonical FROM rate_aliases WHERE alias = ?", (alias,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown alias: {alias}")
        return row[0]


def get_economic_report(year: int) -> Dict[str, str]:
    """Return a dictionary describing the economic report for *year*.

    Keys in the returned dict: report_id, title, released_on, year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT report_id, title, released_on, year FROM economic_reports WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No economic report found for year {year}.")
        report_id, title, released_on, year_val = row
        return {
            "report_id": report_id,
            "title": title,
            "released_on": released_on,
            "year": year_val,
        }


def get_rate_ids_for_report(report_id: int) -> List[int]:
    """Return a list of *rate_id* integers linked to the given `report_id`."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT rate_id FROM interest_rate_reports WHERE report_id = ?",
            (report_id,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]


def get_rate_details(rate_id: int) -> Dict[str, str]:
    """Return a dict with full details for a given `rate_id`. Keys:
        rate_id, year, rate_type, rate_value, published_on
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT rate_id, year, rate_type, rate_value, published_on
            FROM interest_rates
            WHERE rate_id = ?
            """,
            (rate_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"rate_id {rate_id} not found.")
        rid, year, rtype, value, pub_on = row
        return {
            "rate_id": rid,
            "year": year,
            "rate_type": rtype,
            "rate_value": value,
            "published_on": pub_on,
        }


def filter_rate_ids_by_type(rate_ids: List[int], canonical_type: str) -> List[int]:
    """Filter `rate_ids` and keep only those whose rate_type equals `canonical_type`."""
    if not rate_ids:
        return []
    placeholders = ",".join(["?"] * len(rate_ids))
    query = (
        f"SELECT rate_id FROM interest_rates "
        f"WHERE rate_id IN ({placeholders}) AND rate_type = ?"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (*rate_ids, canonical_type))
        return [row[0] for row in cur.fetchall()]


def get_rate_value(rate_id: int) -> float:
    """Return only the numeric *rate_value* for a given `rate_id`."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT rate_value FROM interest_rates WHERE rate_id = ?", (rate_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"rate_id {rate_id} not found.")
        return float(row[0])


def compute_difference(value_a: float, value_b: float) -> float:
    """Return the absolute difference between two numbers (helper math tool)."""
    return abs(value_a - value_b)

# ---------------------------------------------------------------------------
# Additional *distractor* tools (not needed for the correct plan but visible
# to the agent to increase search space).  They deliberately sound useful but
# will not help answer the benchmark question.
# ---------------------------------------------------------------------------

def list_available_rate_types() -> List[str]:
    """Return all distinct canonical rate types stored in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT rate_type FROM interest_rates")
        return [row[0] for row in cur.fetchall()]


def get_random_economic_headline(year: int) -> str:
    """Return the title of the economic report for *year* (harmless distraction)."""
    report = get_economic_report(year)
    return report["title"]
