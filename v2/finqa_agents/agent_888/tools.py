import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper to open a new sqlite connection for every call (simple & stateless).
# ---------------------------------------------------------------------------

def _open_conn():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH.as_posix()}' not found. Make sure that the synthetic_db_generator.py "
            "script has been executed before using the tools."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def find_company_id(company_name: str) -> int:
    """Return the internal numeric id of a company given (part of) its name.

    The search is case-insensitive and matches the beginning of the stored
    company name. Raises ValueError if no company can be uniquely identified.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, name
              FROM companies
             WHERE LOWER(name) LIKE LOWER(?) || '%'
            """,
            (company_name.strip(),),
        )
        rows = cur.fetchall()
        if len(rows) == 0:
            raise ValueError(f"No company found matching '{company_name}'.")
        if len(rows) > 1:
            raise ValueError(
                f"Ambiguous company name '{company_name}'. Matches: {[r[1] for r in rows]}"
            )
        return rows[0][0]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_cumulative_index_value(company_id: int, period: str) -> float:
    """Return the reported cumulative 5-year index value for a company and period.

    Example period strings: '12/07', '12/12', etc.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT index_value
              FROM shareholder_returns
             WHERE company_id = ? AND period = ?
            """,
            (company_id, period),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No index value found for company id {company_id} and period '{period}'."
            )
        return row[0]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def compute_percentage_increase(base_value: float, final_value: float) -> float:
    """Compute the raw percentage increase given initial (base) and final values.

    Both numbers are expected to be in the same units (e.g., index points). The
    return value is *not* multiplied by 100 – for an index that starts at 100
    the percentage increase is simply final − base.
    """
    return final_value - base_value
