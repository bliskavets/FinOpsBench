import sqlite3
from pathlib import Path
from typing import Optional

"""
A lightweight toolbox that exposes high-level, domain-meaningful helpers on top of the
underlying SQLite database produced by ``synthetic_db_generator.py``.  The helpers hide
SQL details from the agent and force it to combine information returned by several
calls in order to obtain the final answer.

NOTE:
    * No direct SQL access is given to the agent, only these abstractions.
    * All monetary figures are expressed in millions of U.S. dollars exactly as they
      appear in the original narrative.
"""

# Location of the SQLite database (created by ``synthetic_db_generator.py``)
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed to the agent)
###############################################################################

def _query_single_value(
    sql: str,
    params: tuple,
    column_name: str,
) -> Optional[int]:
    """Utility to fetch a single INT cell from the DB (or ``None`` if not found)."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

###############################################################################
# PUBLIC TOOLS – these are the only functions visible to the agent
###############################################################################

def get_adverse_after_tax_impact(risk_type: str, year: int) -> Optional[int]:
    """Return the *adverse* after-tax impact (in millions) for the given risk and year.

    An adverse impact is recorded as a *negative* integer in the database. If the
    combination of (risk_type, year) is not present, the function returns ``None``.
    """
    sql = (
        "SELECT adverse_mn FROM impacts WHERE risk_type = ? AND year = ? LIMIT 1"
    )
    return _query_single_value(sql, (risk_type, year), "adverse_mn")


def get_positive_after_tax_impact(risk_type: str, year: int) -> Optional[int]:
    """Return the *positive* after-tax impact (in millions) for the given risk and year.

    A positive impact is recorded as a *positive* integer in the database. If the
    combination of (risk_type, year) is not present, the function returns ``None``.
    """
    sql = (
        "SELECT positive_mn FROM impacts WHERE risk_type = ? AND year = ? LIMIT 1"
    )
    return _query_single_value(sql, (risk_type, year), "positive_mn")


__all__ = [
    "get_adverse_after_tax_impact",
    "get_positive_after_tax_impact",
]