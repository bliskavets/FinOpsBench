import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helper – opens a *read-only* connection so accidental writes from
# a tool invocation will error out.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default location created by the generator


def _open_conn():
    """Return a read-only connection to the SQLite database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are exposed to the agent.
# Each function contains a concise natural-language docstring which the agent
# can rely on when deciding which tool to call next.
# ---------------------------------------------------------------------------

def get_company_id_by_name(company_name: str) -> Optional[int]:
    """Return the internal id of the company whose *name* matches
    *company_name* (case-insensitive).  Returns None if the company does not
    exist in the database."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT company_id
        FROM   companies
        WHERE  LOWER(name) = LOWER(?)
        LIMIT 1;
        """,
        (company_name,),
    )
    row = cur.fetchone()
    conn.close()
    return int(row[0]) if row else None


def find_facility_ids(company_id: int, keyword: str) -> List[int]:
    """Return a list of facility ids that belong to *company_id* and whose
    description contains *keyword* (case-insensitive).  Can return an empty
    list if nothing matches."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT facility_id
        FROM   facilities
        WHERE  company_id = ?
          AND   LOWER(description) LIKE '%' || LOWER(?) || '%';
        """,
        (company_id, keyword),
    )
    rows = cur.fetchall()
    conn.close()
    return [int(r[0]) for r in rows]


def list_tranche_ids(facility_id: int) -> List[int]:
    """Return all tranche ids that are part of the specified *facility_id*.
    If the facility has no tranches, an empty list is returned (should not
    happen because every facility is seeded with at least one tranche)."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT tranche_id
        FROM   facility_tranches
        WHERE  facility_id = ?;
        """,
        (facility_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [int(r[0]) for r in rows]


def get_tranche_commitment_millions(tranche_id: int) -> Optional[float]:
    """Return the commitment (in millions) for *tranche_id*. Returns None if
    the tranche is not found."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT commitment_millions FROM facility_tranches WHERE tranche_id = ?;""",
        (tranche_id,),
    )
    row = cur.fetchone()
    conn.close()
    return float(row[0]) if row else None


def get_letter_of_credit_utilisation_millions(tranche_id: int, utilisation_date: str) -> float:
    """Return the aggregate amount (in millions) of *letter-of-credit* type
    utilisations that were outstanding for *tranche_id* on *utilisation_date*
    (ISO YYYY-MM-DD).  If none are found, 0.0 is returned."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(amount_millions), 0)
        FROM   utilisations
        WHERE  tranche_id = ?
          AND  utilisation_date = ?
          AND  utilisation_type = 'letter_of_credit';
        """,
        (tranche_id, utilisation_date),
    )
    amt = cur.fetchone()[0]
    conn.close()
    return float(amt or 0.0)


# ------------------------------ Distractor tools ---------------------------

def get_cash_borrowing_utilisation_millions(tranche_id: int, utilisation_date: str) -> float:
    """Return the amount (in millions) of *cash borrowing* utilisations for
    *tranche_id* on the specified date. Mostly useful for cash-draw analyses
    and irrelevant when the question concerns letters of credit."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(amount_millions), 0)
        FROM   utilisations
        WHERE  tranche_id = ?
          AND  utilisation_date = ?
          AND  utilisation_type = 'cash_borrowing';
        """,
        (tranche_id, utilisation_date),
    )
    amt = cur.fetchone()[0]
    conn.close()
    return float(amt or 0.0)


def get_usd_fx_rate(fx_date: str) -> float:
    """Return the USD/ USD FX rate on *fx_date*. Always 1.0 in this synthetic
    database but included to mimic real-world multi-currency environments."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT usd_rate FROM exchange_rates WHERE fx_date = ? AND currency = 'USD' LIMIT 1;""",
        (fx_date,),
    )
    row = cur.fetchone()
    conn.close()
    return float(row[0]) if row else 1.0


__all__ = [
    # core
    "get_company_id_by_name",
    "find_facility_ids",
    "list_tranche_ids",
    "get_tranche_commitment_millions",
    "get_letter_of_credit_utilisation_millions",
    # distractors
    "get_cash_borrowing_utilisation_millions",
    "get_usd_fx_rate",
]