"""tools_augmented.py

An extended set of abstractions on top of the *augmented* synthetic_finance.db
created in step-5.  The goal is to expose small, composable helpers such that an
agent has to perform multiple tool calls (multi-hop reasoning) to reach the
final answer.  No direct SQL access is provided.
"""

from typing import List, Optional
import sqlite3

# -----------------------------------------------------------------------------
# Internal helpers
# -----------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"

def _connect():
    """Return a *read-only* sqlite3 connection to the synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?immutable=1", uri=True)

# -----------------------------------------------------------------------------
# Public tools (documented, callable by an agent)
# -----------------------------------------------------------------------------

def fetch_issuer_id(issuer_name: str) -> Optional[int]:
    """
    Look up the internal *issuer_id* for a given *issuer_name*.

    Returns the integer ID if found, otherwise ``None``.
    """
    query = "SELECT id FROM issuers WHERE name = ? LIMIT 1;"
    with _connect() as con:
        row = con.execute(query, (issuer_name,)).fetchone()
    return row[0] if row else None


def fetch_instrument_id(instrument_type: str) -> Optional[int]:
    """
    Look up the internal *instrument_id* for a given instrument type such as
    ``"notes"``, ``"reinsurance"`` or ``"subordinated debt"``.

    Returns the integer ID if found, otherwise ``None``.
    """
    query = "SELECT id FROM instruments WHERE instrument_type = ? LIMIT 1;"
    with _connect() as con:
        row = con.execute(query, (instrument_type,)).fetchone()
    return row[0] if row else None


def list_issuance_amounts(
    issuer_id: int,
    instrument_id: int,
    start_year: int,
    end_year: int,
) -> List[int]:
    """
    Return a list of *amount_thousand* values (integers) for every issuance that
    matches **all** of the following filters:
      • *issuer_id*          – Mandatory exact match.
      • *instrument_id*      – Mandatory exact match.
      • *issue year between* – *start_year* and *end_year* **inclusive**.

    The amounts are stored *in thousands of US dollars*, exactly as written in
    the scenario.
    """
    sql = (
        "SELECT amount_thousand FROM issuances "
        "WHERE issuer_id = ? AND instrument_id = ? "
        "AND CAST(strftime('%Y', issue_date) AS INTEGER) BETWEEN ? AND ?;"
    )
    with _connect() as con:
        rows = con.execute(sql, (issuer_id, instrument_id, start_year, end_year)).fetchall()
    return [r[0] for r in rows]


def aggregate_amounts(amounts: List[int]) -> int:
    """Return the arithmetic sum of the supplied integers."""
    return sum(amounts)

# -----------------------------------------------------------------------------
# Supplementary / potentially distracting helpers (agents are free to use them)
# -----------------------------------------------------------------------------

def list_all_issuers() -> List[str]:
    """Return the *names* of every issuer present in the database."""
    with _connect() as con:
        rows = con.execute("SELECT name FROM issuers ORDER BY name;").fetchall()
    return [r[0] for r in rows]


def list_instruments_for_issuer(issuer_id: int) -> List[str]:
    """
    List every distinct *instrument_type* this issuer has ever issued.  Useful
    for exploratory analysis but **not** required for solving the target
    question.
    """
    sql = (
        "SELECT DISTINCT instruments.instrument_type "
        "FROM issuances "
        "JOIN instruments ON instruments.id = issuances.instrument_id "
        "WHERE issuer_id = ? ORDER BY instrument_type;"
    )
    with _connect() as con:
        rows = con.execute(sql, (issuer_id,)).fetchall()
    return [r[0] for r in rows]


def thousand_to_absolute(amount_thousand: int) -> int:
    """
    Convert a value expressed *in thousands* of dollars into the absolute dollar
    amount (multiply by 1,000).  This helper is *not* needed for the final
    answer (which remains in thousands) but is provided for completeness.
    """
    return amount_thousand * 1_000
