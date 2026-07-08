"""tools_augmented.py

Extended toolset built on top of the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.
All tools are thin abstractions on top of the SQLite database – the agent
never receives direct SQL access.  The selection deliberately contains a
mix of helpful and distractor utilities so that a reasoning chain with
several hops is required to reach the final answer.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict  # <- fixed: removed trailing comma that caused SyntaxError

DB_PATH = "synthetic_finance.db"  # default location set by the DB generator


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection to the finance database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public API – **TOOLS** available to the agent
# ---------------------------------------------------------------------------


def list_available_share_types() -> List[str]:
    """Return the list of all share *codes* that exist in the database.

    Example output: ["NIPU", "RSU", "DSU", "ESPP"]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM share_types ORDER BY code ASC")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_share_type_description(code: str) -> str:
    """Given a share *code*, return its human-readable *description*.
    Raises ``ValueError`` if the code does not exist.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT description FROM share_types WHERE code = ?", (code,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown share type code '{code}'")
    return row[0]


def list_snapshot_dates_for_type(code: str, ascending: bool = True) -> List[str]:
    """Return all *report dates* (ISO YYYY-MM-DD) available for the given
    share *code*.  Set *ascending* to ``False`` for reverse chronological
    ordering.
    """
    order = "ASC" if ascending else "DESC"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT s.report_date
            FROM share_snapshots AS s
            JOIN share_types AS t ON t.id = s.type_id
            WHERE t.code = ?
            ORDER BY s.report_date {order}
            """,
            (code,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_last_snapshot_in_year(code: str, year: int) -> str:
    """Return the *report date* (ISO string) of the **latest** snapshot
    available for *code* in the given *year*.
    Raises ``RuntimeError`` if the year has no snapshots.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT MAX(s.report_date)
            FROM share_snapshots AS s
            JOIN share_types  AS t ON t.id = s.type_id
            WHERE t.code = ? AND substr(s.report_date,1,4) = ?
            """,
            (code, str(year)),
        )
        row = cur.fetchone()
    date = row[0]
    if date is None:
        raise RuntimeError(f"No snapshot found for share type '{code}' in year {year}")
    return date


def get_share_count_on_date(code: str, report_date: str) -> int:
    """Return the *share_count* (in thousands) for *code* on the specified
    *report_date* (YYYY-MM-DD).  Raises ``ValueError`` if the pair does not
    exist.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.share_count
            FROM share_snapshots AS s
            JOIN share_types AS t ON t.id = s.type_id
            WHERE t.code = ? AND s.report_date = ?
            """,
            (code, report_date),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No snapshot for share type '{code}' on date '{report_date}'"
        )
    return int(row[0])


# ------------------------
# Distractor / bonus tools
# ------------------------


def summarize_grant_activity(code: str, year: int) -> Dict[str, int]:
    """Return a *summary* of grant activity (granted, vested, forfeited)
    for the given share *code* and *year*.  The information is **NOT**
    needed for the target question but could be useful for other
    analyses.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(ga.granted),0),
                   COALESCE(SUM(ga.vested),0),
                   COALESCE(SUM(ga.forfeited),0)
            FROM   grant_activity AS ga
            JOIN   share_types    AS t ON t.id = ga.type_id
            WHERE  t.code = ? AND substr(ga.activity_date,1,4) = ?
            """,
            (code, str(year)),
        )
        row = cur.fetchone()
    return {"granted": row[0], "vested": row[1], "forfeited": row[2]}


def get_quarterly_average_shares(code: str, year: int) -> float:
    """Return the arithmetic average of quarter-end share counts for the
    specified *code* in *year*.  Provided mainly as a potential red herring.
    """
    dates = [d for d in list_snapshot_dates_for_type(code) if d.startswith(str(year))]
    if not dates:
        raise RuntimeError(f"No quarterly snapshots for {code} in {year}")
    counts = [get_share_count_on_date(code, d) for d in dates]
    return sum(counts) / len(counts)


# Expose public names in __all__ so that wildcard imports remain stable.
__all__ = [
    "list_available_share_types",
    "get_share_type_description",
    "list_snapshot_dates_for_type",
    "get_last_snapshot_in_year",
    "get_share_count_on_date",
    "summarize_grant_activity",
    "get_quarterly_average_shares",
]
