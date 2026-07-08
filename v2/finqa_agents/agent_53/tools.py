import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

DB_PATH = Path("synthetic_finance.db")

# ----------------------------------------------------------------------------
# Helper (internal) – opens a read-only connection to the SQLite database
# ----------------------------------------------------------------------------

def _open_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    # Use URI mode to open read-only; prevents accidental writes by an agent.
    uri = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ----------------------------------------------------------------------------
# Public tools – these are the only functions the agent will see.
# ----------------------------------------------------------------------------

def get_total_senior_secured_transition_bonds_amount() -> int:
    """
    Return the total face value (in thousands of USD) of all senior secured
    transition bonds issued by Entergy Gulf States Reconstruction Funding I, LLC.
    The amount corresponds to the figure labelled "total senior secured
    transition bonds" in the company’s disclosure.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_amount_thousand
            FROM bond_totals
            WHERE bond_type = 'senior secured transition bonds'
            """
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Total amount for senior secured transition bonds not found in database.")
        return int(row[0])


def list_transition_bonds_due_in_year(year: int) -> List[Dict[str, Optional[int]]]:
    """
    Return a list with information about each tranche of transition bonds that
    matures in the specified calendar year.

    Each list element is a dict containing:
        - tranche_name (str)
        - interest_rate (float, expressed as a percentage – e.g. 5.51 for 5.51%)
        - amount_thousand (int, face value in thousands of USD)

    Example:
        >>> list_transition_bonds_due_in_year(2022)
        [{'tranche_name': 'tranche a-3', 'interest_rate': 5.93, 'amount_thousand': 114400}]
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT tranche_name, interest_rate, amount_thousand
            FROM transition_bonds
            WHERE due_year = ?
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [
        {
            "tranche_name": r[0],
            "interest_rate": float(r[1]),
            "amount_thousand": int(r[2]),
        }
        for r in rows
    ]


def sum_transition_bonds_amount_due_in_year(year: int) -> int:
    """
    Convenience wrapper that returns the combined face value (in thousands of
    USD) of all tranches that mature in *year*.
    """
    tranches = list_transition_bonds_due_in_year(year)
    return sum(t["amount_thousand"] for t in tranches)

# ----------------------------------------------------------------------------
# __all__ – only exported names below will be visible when doing
# `from tools import *`.  This keeps the internal helpers private.
# ----------------------------------------------------------------------------

__all__ = [
    "get_total_senior_secured_transition_bonds_amount",
    "list_transition_bonds_due_in_year",
    "sum_transition_bonds_amount_due_in_year",
]