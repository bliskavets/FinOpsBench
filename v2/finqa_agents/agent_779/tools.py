import sqlite3
from pathlib import Path
from typing import List, Union

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _connect():
    """Utility to get a sqlite3 connection to the synthetic finance database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic database not found at {_DB_PATH}. Make sure to run the synthetic_db_generator first."
        )
    con = sqlite3.connect(str(_DB_PATH))
    con.row_factory = sqlite3.Row
    return con


# ---------------------------------------------------------------------------
# TOOLS (these are the only public functions exposed to an LLM agent)
# ---------------------------------------------------------------------------


def get_all_report_dates() -> List[str]:
    """
    Return a list with all unique quarterly report dates (ISO string YYYY-MM-DD)
    that are present in the cumulative_returns table. The list is **not**
    guaranteed to be ordered – an agent must decide how to use it.
    """
    with _connect() as con:
        cur = con.cursor()
        cur.execute("SELECT DISTINCT report_date FROM cumulative_returns;")
        dates = [row[0] for row in cur.fetchall()]
    return dates


def get_company_return_on_date(company_name: str, report_date: str) -> Union[float, None]:
    """
    Given a company name and a report date (ISO string), return the cumulative
    total return for that company on that date. If no record exists, the
    function returns None.
    """
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT cr.cumulative_return
            FROM cumulative_returns cr
            JOIN companies c ON c.company_id = cr.company_id
            WHERE c.company_name = ? AND cr.report_date = ?;
            """,
            (company_name.lower(), report_date),
        )
        row = cur.fetchone()
    return float(row[0]) if row else None


def list_companies() -> List[str]:
    """
    Return the list of all company / index names available in the database.
    """
    with _connect() as con:
        cur = con.cursor()
        cur.execute("SELECT company_name FROM companies ORDER BY company_name;")
        names = [row[0] for row in cur.fetchall()]
    return names
