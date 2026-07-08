import sqlite3
from typing import List, Optional, Tuple

"""
A richer – and intentionally more fragmented – tool layer that sits on top of the
augmented SQLite schema produced by `synthetic_db_generator_augmented.py`.

The goal is to make agents perform several reasoning and database-access steps
before the final answer can be assembled.  Consequently the information path is
split across a handful of narrowly-scoped functions rather than a single
catch-all helper.
"""

DB_PATH = "synthetic_finance.db"  # default location used by the DB generator

# ---------------------------------------------------------------------------
# Internal helper utilities (not meant to be exposed to the agent)           |
# ---------------------------------------------------------------------------

def _fetch_single(query: str, params: Tuple) -> Optional[Tuple]:
    """Return the first row matching the query or ``None`` if no row exists."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public agent-facing tool functions                                         |
# ---------------------------------------------------------------------------

def get_company_id(name_substring: str) -> int:
    """Return the *company_id* whose *name* contains the supplied substring.

    This allows an agent to discover the numeric identifier required by other
    tools without being told the ID up-front.
    """
    row = _fetch_single(
        "SELECT company_id FROM companies WHERE LOWER(name) LIKE LOWER(?) LIMIT 1;",
        (f"%{name_substring}%",),
    )
    if row is None:
        raise ValueError(f"No company matches substring '{name_substring}'.")
    return row[0]


def list_available_years(company_id: int) -> List[int]:
    """List all fiscal years for which a *financial_report* exists for a company."""
    rows = _fetch_all(
        "SELECT DISTINCT year FROM financial_reports WHERE company_id = ? ORDER BY year;",
        (company_id,),
    )
    return [r[0] for r in rows]


def get_report_id(company_id: int, year: int) -> int:
    """Fetch the *report_id* for a given company in a particular year."""
    row = _fetch_single(
        "SELECT report_id FROM financial_reports WHERE company_id = ? AND year = ?;",
        (company_id, year),
    )
    if row is None:
        raise ValueError(f"No report for company_id={company_id} in year {year}.")
    return row[0]


def discover_segment_codes() -> List[str]:
    """Return a list of all canonical segment *codes* present in the DB."""
    rows = _fetch_all("SELECT code FROM segments ORDER BY code;")
    return [r[0] for r in rows]


def get_segment_revenue(report_id: int, segment_code: str) -> float:
    """Return the *revenue* metric for *segment_code* within the specified report.

    Parameters
    ----------
    report_id : int
        The unique identifier of the annual report (obtained via
        `get_report_id`).
    segment_code : str
        Canonical short code such as "e&p", "total".
    """
    row = _fetch_single(
        """
        SELECT rs.value
        FROM report_segments AS rs
        JOIN segments AS s ON s.segment_id = rs.segment_id
        WHERE rs.report_id = ? AND LOWER(s.code) = LOWER(?) AND rs.metric = 'revenue';
        """,
        (report_id, segment_code),
    )
    if row is None:
        raise ValueError(
            f"No revenue figure for segment '{segment_code}' in report {report_id}."
        )
    return row[0]

# ---------------------------------------------------------------------------
# Supplementary / decoy tools (may mislead a poorly-reasoning agent)         |
# ---------------------------------------------------------------------------

def get_segment_expenses(report_id: int, segment_code: str) -> float:
    """Return *expenses* for the segment – NOT needed for the target task."""
    row = _fetch_single(
        """
        SELECT rs.value
        FROM report_segments AS rs
        JOIN segments AS s ON s.segment_id = rs.segment_id
        WHERE rs.report_id = ? AND LOWER(s.code) = LOWER(?) AND rs.metric = 'expenses';
        """,
        (report_id, segment_code),
    )
    if row is None:
        raise ValueError(
            f"No expenses figure for segment '{segment_code}' in report {report_id}."
        )
    return row[0]


def list_segments_in_report(report_id: int) -> List[str]:
    """Return all segment *codes* that appear (with any metric) in a report."""
    rows = _fetch_all(
        """
        SELECT DISTINCT s.code
        FROM report_segments AS rs
        JOIN segments AS s ON s.segment_id = rs.segment_id
        WHERE rs.report_id = ?
        ORDER BY s.code;
        """,
        (report_id,),
    )
    return [r[0] for r in rows]
