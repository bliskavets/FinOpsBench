"""tools_augmented.py

A toolbox of **high-level helpers** that sit on top of the *augmented* synthetic
SQLite database (`synthetic_finance.db`).

The design goal is to expose *business* concepts rather than raw SQL so that an
LLM agent must discover and chain the right tools to reach the answer.  Several
auxiliary / decoy utilities are also included to increase the search space and
make the environment less trivial.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Tuple

DB_PATH = "synthetic_finance.db"


# -----------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed to the agent) ------------------------
# -----------------------------------------------------------------------------

def _connect():
    """Return a *new* read-only connection to the SQLite DB."""

    # The immutable=1 query param opens the file in read-only mode which is a
    # good practice for sandbox environments.  It also prevents accidental
    # writes if a tool has a bug.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


# -----------------------------------------------------------------------------
# Public tools -----------------------------------------------------------------
# -----------------------------------------------------------------------------

# 1. COMPANY-LEVEL TOOLS
# -----------------------------------------------------------------------------

def find_company_id(legal_name: str) -> Optional[int]:
    """Return the *id* of the company whose *legal_name* matches **exactly**.

    Example
    -------
    >>> find_company_id("Everest Re Group, Ltd.")
    1
    """
    con = _connect()
    cur = con.cursor()
    cur.execute("""SELECT id FROM companies WHERE legal_name = ?;""", (legal_name,))
    row = cur.fetchone()
    con.close()
    return None if row is None else int(row[0])


def list_companies_in_sector(sector: str) -> List[str]:
    """Return a list of company names operating in *sector* (decoy helper)."""
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """SELECT legal_name FROM companies WHERE LOWER(sector)=LOWER(?);""", (sector,)
    )
    names = [r[0] for r in cur.fetchall()]
    con.close()
    return names


# 2. AWARD-PROGRAM LEVEL TOOLS
# -----------------------------------------------------------------------------

def list_award_programs(company_id: int, award_type: Optional[str] = None) -> List[Dict]:
    """Return award-program rows for a *company*.

    Parameters
    ----------
    company_id : int
        Primary-key from *companies* table.
    award_type : str or None
        Optional filter such as "PSU", "RSU", "Option".  If *None* all types
        are returned.

    Returns
    -------
    List[Dict] with keys: program_id, program_name, award_type
    """
    con = _connect()
    cur = con.cursor()
    if award_type is None:
        cur.execute(
            """SELECT id, program_name, award_type FROM award_programs
                WHERE company_id = ?;""",
            (company_id,),
        )
    else:
        cur.execute(
            """SELECT id, program_name, award_type FROM award_programs
                WHERE company_id = ? AND LOWER(award_type)=LOWER(?);""",
            (company_id, award_type),
        )
    rows = cur.fetchall()
    con.close()
    return [
        {"program_id": r[0], "program_name": r[1], "award_type": r[2]} for r in rows
    ]


def get_program_id_by_name(company_id: int, partial_name: str) -> Optional[int]:
    """Return the *program_id* whose *program_name* contains *partial_name*.
    Intended mostly as a decoy / convenience helper.
    """
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """SELECT id FROM award_programs
            WHERE company_id = ? AND program_name LIKE ? LIMIT 1;""",
        (company_id, f"%{partial_name}%"),
    )
    row = cur.fetchone()
    con.close()
    return None if row is None else int(row[0])


# 3. GRANT-LEVEL TOOLS
# -----------------------------------------------------------------------------

def list_grants(program_id: int, grant_year: Optional[int] = None) -> List[Dict]:
    """Return grants under *program_id*; optionally filter by *grant_year*.

    Output dictionaries have keys: grant_id, grant_year, grant_date, shares_granted
    """
    con = _connect()
    cur = con.cursor()
    if grant_year is None:
        cur.execute(
            """SELECT id, grant_year, grant_date, shares_granted
                 FROM award_grants WHERE program_id = ?;""",
            (program_id,),
        )
    else:
        cur.execute(
            """SELECT id, grant_year, grant_date, shares_granted
                 FROM award_grants WHERE program_id = ? AND grant_year = ?;""",
            (program_id, grant_year),
        )
    rows = cur.fetchall()
    con.close()
    return [
        {
            "grant_id": r[0],
            "grant_year": r[1],
            "grant_date": r[2],
            "shares_granted": r[3],
        }
        for r in rows
    ]


def get_total_shares_in_year(company_id: int, year: int) -> int:
    """Convenience aggregation: total shares (all programs) for *company* in *year*."""
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT SUM(ag.shares_granted)
        FROM award_grants  ag
        JOIN award_programs ap ON ap.id = ag.program_id
        WHERE ap.company_id = ? AND ag.grant_year = ?;
        """,
        (company_id, year),
    )
    val = cur.fetchone()[0]
    con.close()
    return 0 if val is None else int(val)


# 4. VALUATION-LEVEL TOOLS
# -----------------------------------------------------------------------------

def get_valuation(grant_id: int, valuation_type: str = "GrantDate") -> Optional[float]:
    """Return the *fair_value_per_share* for a particular *valuation_type*.

    If multiple rows exist for the same tuple (grant_id, valuation_type) the
    earliest (by valuation_date) is returned.
    """
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT fair_value_per_share
        FROM award_valuations
        WHERE grant_id = ? AND LOWER(valuation_type)=LOWER(?)
        ORDER BY valuation_date ASC
        LIMIT 1;
        """,
        (grant_id, valuation_type),
    )
    row = cur.fetchone()
    con.close()
    return None if row is None else float(row[0])


def get_latest_valuation_for_program(program_id: int) -> Optional[Tuple[int, float]]:
    """Decoy helper: return (grant_id, fair_value) for the most recent valuation in *program*."""
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT av.grant_id, av.fair_value_per_share
        FROM award_valuations av
        JOIN award_grants ag ON ag.id = av.grant_id
        WHERE ag.program_id = ?
        ORDER BY av.valuation_date DESC
        LIMIT 1;
        """,
        (program_id,),
    )
    row = cur.fetchone()
    con.close()
    return None if row is None else (int(row[0]), float(row[1]))


# 5. GENERAL PURPOSE MATH / CONVERSION TOOLS
# -----------------------------------------------------------------------------

def calculate_dollar_value(shares: int, fair_value_per_share: float) -> float:
    """Return *shares* × *fair_value_per_share* in USD."""
    return shares * fair_value_per_share


def convert_to_millions(amount_usd: float, decimals: int = 1) -> float:
    """Convert *amount_usd* to *millions* (rounded)."""
    return round(amount_usd / 1_000_000, decimals)


# 6. DEBUG / INTROSPECTION (OPTIONAL) -----------------------------------------
# -----------------------------------------------------------------------------

def describe_schema() -> str:
    """Return a textual description of the DB schema (decoy / debugging)."""
    con = _connect()
    cur = con.cursor()
    cur.execute("SELECT sql FROM sqlite_master WHERE type='table' ORDER BY name;")
    ddl = "\n\n".join(r[0] for r in cur.fetchall())
    con.close()
    return ddl
