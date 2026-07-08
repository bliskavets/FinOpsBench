import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # all tools will read from this SQLite file

# ---------------------------------------------------------------------------
# Low-level helper (not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[int]:
    """Executes a query expected to return a single INT result. Returns None if not found."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools – these will be visible to the agent
# ---------------------------------------------------------------------------

def list_debt_maturity_years() -> List[str]:
    """
   Return a list of individual calendar year labels (e.g. "2008", "2009", …) for which the
    company has disclosed scheduled payments of long-term debt, including capital leases.
    Aggregate lines such as "thereafter" or "total cash obligations" are excluded so the
    caller gets only the explicit year buckets that precede them.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year_label
            FROM debt_maturities
            WHERE year_label GLOB '20??'  -- exactly four digits starting with 20
            ORDER BY year_label
            """
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_debt_maturity_amount(year_label: str) -> int:
    """
   Given a specific calendar year label (for example "2008"), return the corresponding
    scheduled payment of long-term debt (in thousands of dollars) that the company expects
    to make in that year.  Raises a ValueError if the label is not present.
    """
    value = _fetch_one(
        "SELECT amount_thousands FROM debt_maturities WHERE year_label = ?", (year_label,)
    )
    if value is None:
        raise ValueError(f"No maturity schedule found for year label '{year_label}'.")
    return int(value)


def get_aggregate_debt_value(label: str) -> int:
    """
   Return the amount (in thousands) associated with an aggregate label in the maturity
    schedule such as "thereafter" or "total cash obligations".  Primarily useful for
    reconciliations rather than the main computation.
    """
    value = _fetch_one(
        "SELECT amount_thousands FROM debt_maturities WHERE year_label = ?", (label,)
    )
    if value is None:
        raise ValueError(f"Aggregate label '{label}' not found in the maturity table.")
    return int(value)
