import sqlite3
from datetime import datetime
from typing import List, Tuple

"""
Augmented tools for the synthetic-finance environment
====================================================
These helper functions offer *abstract*, human-readable operations on top of the
SQLite database produced by `synthetic_db_generator_augmented.py`.  They hide
SQL details from the agent and encourage multi-step reasoning.

All amounts are expressed in USD **millions** exactly as stored in the DB.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (internal)
# ---------------------------------------------------------------------------

def _connect():
    """Return a *read-only* connection to the synthetic database."""
    # URI trick makes the database read-only so that an agent cannot mutate it
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tools – these are the functions exposed to the agent.
# ---------------------------------------------------------------------------

# 1️⃣  Discovery helpers ------------------------------------------------------

def list_company_names() -> List[str]:
    """Return all company names present in the database (alphabetical)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT company_name FROM companies ORDER BY company_name;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def list_statement_dates(company_name: str) -> List[str]:
    """Return every statement date (ISO yyyy-mm-dd) on record for a company.

    Example: list_statement_dates("Celanese Corporation") -> ["2004-03-31", "2005-12-31"]
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ds.statement_date
        FROM debt_schedules ds
        JOIN companies c ON c.company_id = ds.company_id
        WHERE c.company_name = ?
        ORDER BY ds.statement_date;
        """,
        (company_name,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_latest_statement_date(company_name: str) -> str:
    """Return the most recent statement date for *company_name* in ISO format."""
    dates = list_statement_dates(company_name)
    if not dates:
        raise ValueError(f"No statement dates found for company '{company_name}'.")
    # Dates are already sorted; take the max to be safe
    latest = max(dates, key=lambda d: datetime.fromisoformat(d))
    return latest

# 2️⃣  Key look-ups -----------------------------------------------------------

def get_schedule_id(company_name: str, statement_date: str) -> int:
    """Return the internal *schedule_id* for a given company and statement date."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ds.schedule_id
        FROM debt_schedules ds
        JOIN companies c ON c.company_id = ds.company_id
        WHERE c.company_name = ? AND ds.statement_date = ?;
        """,
        (company_name, statement_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No debt schedule found for company '{company_name}' on '{statement_date}'."
        )
    return row[0]

# 3️⃣  Financial information retrieval ---------------------------------------

def get_maturity_amount(schedule_id: int, year_label: str) -> int:
    """Fetch the debt-maturity amount (USD millions) for a *single* bucket.

    Example: get_maturity_amount(42, "2008") -> 22
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM debt_maturities
        WHERE schedule_id = ? AND year_label = ?;
        """,
        (schedule_id, year_label),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No maturity for year_label '{year_label}' in schedule_id {schedule_id}."
        )
    return row[0]


def list_maturities_for_range(
    schedule_id: int, start_year: int, end_year: int
) -> List[Tuple[int, int]]:
    """Return (year, amount) pairs for an inclusive calendar-year range.

    Example: list_maturities_for_range(10, 2006, 2008) -> [(2006, 155), (2007, 29), (2008, 22)]
    """
    years = [str(y) for y in range(start_year, end_year + 1)]
    placeholders = ",".join("?" for _ in years)
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT year_label, amount_millions
        FROM debt_maturities
        WHERE schedule_id = ? AND year_label IN ({placeholders});
        """,
        [schedule_id] + years,
    )
    rows = cur.fetchall()
    conn.close()
    # Convert to ints and sort chronologically
    return sorted([(int(lbl), amt) for lbl, amt in rows], key=lambda x: x[0])

# 4️⃣  Generic math helper ----------------------------------------------------

def compute_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of *numbers* (raises if list is empty)."""
    if not numbers:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(numbers) / len(numbers)
