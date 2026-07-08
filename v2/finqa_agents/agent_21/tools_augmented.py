"""tools_augmented.py – Toolbox that wraps the *augmented* synthetic finance
SQLite database created by `synthetic_db_generator_augmented.py`.

The tools purposely expose *only fragmentary* pieces of information so that an
agent must combine several calls (multi-hop reasoning) to reach the answer.  In
particular, nothing here computes the required percentage reduction directly –
that remains the agent’s job.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

###############################################################################
# Internal helpers (NOT exposed)                                              #
###############################################################################

_DB_FILENAME = "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the local synthetic DB."""

    db_path = Path(__file__).parent / _DB_FILENAME
    if not db_path.exists():
        raise RuntimeError(
            "Synthetic finance database not found at expected path: " f"{db_path}"
        )

    # immutable=1 opens the DB in read-only mode; safer for evaluation runners
    return sqlite3.connect(f"file:{db_path}?mode=ro&immutable=1", uri=True)


###############################################################################
# Public tools                                                                #
###############################################################################

def list_repurchase_program_replacements() -> List[Dict[str, str]]:
    """Return every replacement link between repurchase programmes.

    Each element of the resulting list has the keys::

        old_program_id   – integer id of the superseded programme
        new_program_id   – integer id of the replacing programme
        link_date        – ISO date (YYYY-MM-DD) the replacement became active

    Example
    -------
    >>> list_repurchase_program_replacements()
    [
        {'old_program_id': '2', 'new_program_id': '3', 'link_date': '2016-02-01'},
        {'old_program_id': '3', 'new_program_id': '4', 'link_date': '2018-05-10'}
    ]
    """

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT old_program_id, new_program_id, link_date
          FROM program_links
         ORDER BY link_date
        """
    )
    rows = cur.fetchall()
    conn.close()

    return [
        {
            "old_program_id": str(r[0]),
            "new_program_id": str(r[1]),
            "link_date": r[2],
        }
        for r in rows
    ]


def get_program_details(program_id: int) -> Optional[Dict[str, str]]:
    """Return a *single* programme’s details or ``None`` if not found.

    The returned dict contains::

        program_id           – integer, echoed back for convenience
        board_meeting_id     – integer, FK → board_meetings.id
        authorization_cap    – authorised cap expressed in *billions* (str)
        currency             – e.g. "USD"
        status               – one of {active, replaced, closed}
    """

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, board_meeting_id, authorization_cap_bil, currency, status
          FROM repurchase_programs
         WHERE id = ?
        """,
        (program_id,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        return None

    return {
        "program_id": str(row[0]),
        "board_meeting_id": str(row[1]),
        "authorization_cap": str(row[2]),
        "currency": row[3],
        "status": row[4],
    }


def get_board_meeting_date(meeting_id: int) -> Optional[str]:
    """Return the ISO date of a board meeting given its id (or ``None``)."""

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT meeting_date FROM board_meetings WHERE id = ?", (meeting_id,)
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def get_board_meeting_year(meeting_id: int) -> Optional[int]:
    """Shortcut that extracts the *year* component of ``meeting_id``."""

    date = get_board_meeting_date(meeting_id)
    return None if date is None else datetime.fromisoformat(date).year


def get_program_id_by_meeting_year(year: int) -> List[int]:
    """Return programme ids whose *board meeting year* matches ``year``."""

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT p.id
          FROM repurchase_programs AS p
          JOIN board_meetings AS m ON m.id = p.board_meeting_id
         WHERE substr(m.meeting_date, 1, 4) = ?
        """,
        (str(year),),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_authorization_cap_by_program_id(program_id: int) -> Optional[float]:
    """Return the authorised cap (in billions USD) for ``program_id``."""

    details = get_program_details(program_id)
    return None if details is None else float(details["authorization_cap"])


###############################################################################
# Registry – list of (name, fn) pairs that an autoloader can iterate over     #
###############################################################################

__all_tools__: List[Tuple[str, callable]] = [
    ("list_repurchase_program_replacements", list_repurchase_program_replacements),
    ("get_program_details", get_program_details),
    ("get_board_meeting_date", get_board_meeting_date),
    ("get_board_meeting_year", get_board_meeting_year),
    ("get_program_id_by_meeting_year", get_program_id_by_meeting_year),
    ("get_authorization_cap_by_program_id", get_authorization_cap_by_program_id),
]
