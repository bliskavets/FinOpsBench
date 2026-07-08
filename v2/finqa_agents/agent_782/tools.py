import sqlite3
from typing import List, Dict

_DB_PATH = "synthetic_finance.db"  # every tool will open a short-lived connection

# ---------------------------------------------------------------------------
# Helper (internal – NOT exposed to the agent directly)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row


def _fetch_all(query: str, params: tuple = ()):  # noqa: D401 – simple helper
    """Internal helper returning all rows."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def list_note_issuance_ids_for_issuer(issuer: str) -> List[int]:
    """Return a list with the database id of every note issuance for the given issuer name."""
    rows = _fetch_all(
        "SELECT id FROM note_issuances WHERE issuer = ? ORDER BY id", (issuer,)
    )
    return [row[0] for row in rows]


def get_note_issuance_year(note_id: int) -> int:
    """Given a note issuance id, return the calendar year (as an integer) of its issue_date."""
    row = _fetch_one("SELECT issue_date FROM note_issuances WHERE id = ?", (note_id,))
    if row is None:
        raise ValueError(f"No note issuance found with id {note_id}")
    date_str: str = row[0]  # YYYY-MM-DD
    return int(date_str.split("-")[0])


def get_note_issuance_value_thousand(note_id: int) -> int:
    """Given a note issuance id, return the face value expressed in thousands of USD."""
    row = _fetch_one("SELECT value_thousand FROM note_issuances WHERE id = ?", (note_id,))
    if row is None:
        raise ValueError(f"No note issuance found with id {note_id}")
    return int(row[0])


def get_note_issuance_series(note_id: int) -> str:
    """Return the series label of a particular note issuance (purely informational)."""
    row = _fetch_one("SELECT series FROM note_issuances WHERE id = ?", (note_id,))
    if row is None:
        raise ValueError(f"No note issuance found with id {note_id}")
    return row[0]