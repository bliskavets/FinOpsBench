import sqlite3
from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Database connection helper
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Return a connection to the augmented synthetic finance database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------------------------------------------------------
# Core tools that can be combined to reach the solution
# ---------------------------------------------------------------------------

def lookup_issuer_id(issuer_name: str) -> int:
    """Return the unique id of an issuer given its name (case-insensitive)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM issuers WHERE LOWER(name) = LOWER(?)",
            (issuer_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Issuer '{issuer_name}' not found in database")
        return int(row[0])


def list_security_issuance_ids(issuer_id: int) -> List[int]:
    """Return all security_issuance record ids that belong to the issuer."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM security_issuances WHERE issuer_id = ? ORDER BY issue_date",
            (issuer_id,),
        )
        return [int(row[0]) for row in cur.fetchall()]


def filter_issuance_ids_by_period(
    issuance_ids: List[int], start_date: str, end_date: str
) -> List[int]:
    """Filter issuance ids keeping only those issued between start_date and
    end_date inclusive (dates must be in YYYY-MM-DD)."""
    if not issuance_ids:
        return []
    with _get_connection() as conn:
        cur = conn.cursor()
        placeholder = ",".join(["?"] * len(issuance_ids))
        cur.execute(
            f"""
            SELECT id FROM security_issuances
            WHERE id IN ({placeholder})
              AND issue_date >= ?
              AND issue_date <= ?
            """,
            issuance_ids + [start_date, end_date],
        )
        return [int(row[0]) for row in cur.fetchall()]


def list_note_ids_from_issuances(issuance_ids: List[int]) -> List[int]:
    """Given a list of issuance ids, return the corresponding note ids."""
    if not issuance_ids:
        return []
    with _get_connection() as conn:
        cur = conn.cursor()
        placeholder = ",".join(["?"] * len(issuance_ids))
        cur.execute(
            f"SELECT id FROM notes WHERE issuance_id IN ({placeholder})",
            issuance_ids,
        )
        return [int(r[0]) for r in cur.fetchall()]


def get_note_details(note_id: int) -> Dict[str, Any]:
    """Return a dictionary with 'face_value_thousand' and 'currency_code' for a note."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT face_value_thousand, currency_code FROM notes WHERE id = ?",
            (note_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No note found with id {note_id}")
        return {"face_value_thousand": int(row[0]), "currency_code": row[1]}


def sum_face_values_thousand(note_ids: List[int]) -> int:
    """Aggregate face_value_thousand across the given note ids (no FX conversion)."""
    if not note_ids:
        return 0
    with _get_connection() as conn:
        cur = conn.cursor()
        placeholder = ",".join(["?"] * len(note_ids))
        cur.execute(
            f"SELECT SUM(face_value_thousand) FROM notes WHERE id IN ({placeholder})",
            note_ids,
        )
        total = cur.fetchone()[0]
        return int(total) if total is not None else 0

# ---------------------------------------------------------------------------
# Supplementary / distractor tools
# ---------------------------------------------------------------------------

def convert_thousand_to_usd(amount_thousand: int, currency_code: str) -> float:
    """Convert an amount expressed in 'thousand <currency>' to thousand USD.

    For example, 100 (thousand EUR) × 1.12  ≈ 112 (thousand USD).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT usd_rate FROM currencies WHERE code = ?", (currency_code,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Currency '{currency_code}' not recognised")
        rate = float(row[0])
        return amount_thousand * rate


def count_total_issuances_for_issuer(issuer_name: str) -> int:
    """Return a quick tally of how many security issuances a given issuer has."""
    issuer_id = lookup_issuer_id(issuer_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM security_issuances WHERE issuer_id = ?",
            (issuer_id,),
        )
        return int(cur.fetchone()[0])
