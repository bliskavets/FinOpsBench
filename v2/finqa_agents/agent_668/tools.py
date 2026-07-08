import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH_DEFAULT = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper: internal connection creator (each tool opens its own short-lived
# connection so they can be used independently).
# ---------------------------------------------------------------------------

def _open_conn(db_path: Path = DB_PATH_DEFAULT):
    """Open a read-only SQLite connection to *db_path*."""
    # URI with query parameter immutable=1 gives us a read-only connection and
    # also allows opening the file even if other processes keep it open.
    uri = f"file:{db_path.as_posix()}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_federal_settlement_total(year: int) -> float:
    """Return the sum (in millions) of all federal settlement adjustments that
    occurred in *year*.

    A *federal* settlement is a record in the ``settlements`` table whose
    ``category`` column equals the string "federal" (case-insensitive).
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(amount_million), 0)
            FROM settlements
            WHERE year = ? AND lower(category) = 'federal'
            """,
            (year,),
        )
        (total,) = cur.fetchone()
    return float(total)


def get_state_settlement_total(year: int) -> float:
    """Return the sum (in millions) of all **state** settlement adjustments that
    occurred in *year*.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(amount_million), 0)
            FROM settlements
            WHERE year = ? AND lower(category) = 'state'
            """,
            (year,),
        )
        (total,) = cur.fetchone()
    return float(total)


def list_settlement_descriptions(year: int) -> List[Tuple[int, str, str]]:
    """Return a list of tuples ``(id, category, description)`` for all settlement
    rows that belong to *year*.  This tool is useful when an agent wants to
    inspect the available granular data before deciding which further tools to
    call.  Amounts are intentionally omitted so that follow-up calls are
    required to obtain the actual numeric values, encouraging multi-hop
    reasoning.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, category, description
            FROM settlements
            WHERE year = ?
            ORDER BY id
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [(int(r[0]), str(r[1]), str(r[2])) for r in rows]


def get_settlement_amount(settlement_id: int) -> float:
    """Return the ``amount_million`` (positive value) for the settlement row
    whose primary key equals *settlement_id*.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million FROM settlements WHERE id = ?
            """,
            (settlement_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No settlement found with id={settlement_id}")
    return float(row[0])
