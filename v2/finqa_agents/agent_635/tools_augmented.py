import sqlite3
from typing import List, Dict, Tuple

"""
A richer set of data–access helpers that sit **on top** of the underlying
SQLite database produced by `synthetic_db_generator_augmented.py`.

The helpers are intentionally granular so that an agent must compose several
calls to arrive at the final solution.  Some helpers return information that
is *not* directly useful for the target question – these are provided to
increase the search space and thus the difficulty of the environment.
"""

_DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal utils
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection (fallback to normal if not supported)."""
    try:
        return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Core discovery helpers (intended to be chained by the agent)
# ---------------------------------------------------------------------------

def get_available_debt_classifications() -> List[str]:
    """Return every distinct classification string present inside `debt_issues`."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT classification FROM debt_issues ORDER BY classification;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def list_issue_ids_by_classification(classification: str) -> List[int]:
    """Return **all** issue_ids that belong to the requested classification."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT issue_id FROM debt_issues WHERE classification = ? ORDER BY issue_id;",
        (classification,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_issue_description(issue_id: int) -> str:
    """Fetch the human-readable textual description for a single debt issue."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT description FROM debt_issues WHERE issue_id = ?;", (issue_id,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown issue_id {issue_id}")
    return row[0]


# ---------------------------------------------------------------------------
# Maturity-schedule helpers
# ---------------------------------------------------------------------------

def list_due_years_for_issue(issue_id: int) -> List[int]:
    """Return every calendar year for which the specified issue has a maturity."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT due_year FROM maturity_schedule WHERE issue_id = ? ORDER BY due_year;",
        (issue_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_maturity_amount(issue_id: int, year: int) -> int:
    """Return the *amount (in thousands)* due for a single issue in a given year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_thousands FROM maturity_schedule
        WHERE issue_id = ? AND due_year = ?;
        """,
        (issue_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No maturity found for issue {issue_id} in year {year}")
    return row[0]


def list_maturities_between_years(issue_id: int, start_year: int, end_year: int) -> List[Tuple[int, int]]:
    """Return sorted (year, amount_thousands) pairs within the inclusive window."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT due_year, amount_thousands FROM maturity_schedule
        WHERE issue_id = ? AND due_year BETWEEN ? AND ?
        ORDER BY due_year;
        """,
        (issue_id, start_year, end_year),
    )
    rows = cur.fetchall()
    conn.close()
    return [(r[0], r[1]) for r in rows]


# ---------------------------------------------------------------------------
# Convenience wrappers (some of which are *decoys*)
# ---------------------------------------------------------------------------

def get_total_maturities_for_classification(classification: str, start_year: int, end_year: int) -> int:
    """Aggregate *all* maturities for *all* issues belonging to a classification.

    This helper is *broad* – it will happily combine unrelated issues.  It can
    therefore be a pitfall if the agent is not careful about the requested
    time window or classification.
    """
    total = 0
    issue_ids = list_issue_ids_by_classification(classification)
    for iid in issue_ids:
        for yr, amt in list_maturities_between_years(iid, start_year, end_year):
            total += amt
    return total


def get_random_issue_id() -> int:
    """Return one arbitrary issue_id.  (Mostly useless – included as noise.)"""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT issue_id FROM debt_issues ORDER BY RANDOM() LIMIT 1;")
    row = cur.fetchone()
    conn.close()
    return row[0] if row else -1


__all__ = [
    # discovery
    "get_available_debt_classifications",
    "list_issue_ids_by_classification",
    "get_issue_description",
    # maturities
    "list_due_years_for_issue",
    "get_maturity_amount",
    "list_maturities_between_years",
    # convenience / noisy wrappers
    "get_total_maturities_for_classification",
    "get_random_issue_id",
]
