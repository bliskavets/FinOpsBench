import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper – internal connection creator (read-only mode where supported).
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a *short-lived* connection to the synthetic finance DB."""
    # The "uri=true" trick lets us open the DB in read-only mode on newer
    # SQLite versions yet still works when read-only is not enforced.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tools exposed to the agent.
# ---------------------------------------------------------------------------

def get_expense_yoy_change(category: str) -> Optional[float]:
    """Return the year-over-year change (in USD millions) for the given expense.

    Parameters
    ----------
    category : str
        The exact name of the expense line (case-insensitive match).

    Returns
    -------
    float | None
        The numeric *signed* change between 2016 and 2015 expressed in million
        USD, or ``None`` if no record is found.
    """
    with _get_conn() as con:
        cur = con.execute(
            """
            SELECT yoy_change_musd
            FROM   expense_changes
            WHERE  LOWER(category) = LOWER(?)
            """,
            (category,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_amortization_years(category: str) -> Optional[int]:
    """Return the number of years over which the expense is amortised.

    If no specific policy exists for *category*, the function returns 1 (i.e.
    the amount is fully recognised in the same year).
    """
    with _get_conn() as con:
        cur = con.execute(
            """
            SELECT amortization_years
            FROM   amortization_policies
            WHERE  LOWER(category) = LOWER(?)
            """,
            (category,),
        )
        row = cur.fetchone()
        return row[0] if row else 1  # default: no amortisation


def list_all_expense_categories() -> list[str]:
    """Return a list of *all* expense categories stored in the database.

    This utility may help an agent discover the correct category name before
    requesting its numeric values.
    """
    with _get_conn() as con:
        cur = con.execute("SELECT category FROM expense_changes ORDER BY category;")
        return [r[0] for r in cur.fetchall()]