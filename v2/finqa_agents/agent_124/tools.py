import sqlite3
from typing import List

# All tools rely on the local SQLite database produced by `synthetic_db_generator.py`.
# By default the database is named `synthetic_finance.db` and is stored in the
# current working directory.  If a different path is desired, change DB_PATH.
DB_PATH = "synthetic_finance.db"


def _query_db(query: str, params: tuple = ()):  # internal helper
    """Run a read-only SELECT query against the SQLite DB and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools that an agent can call.
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """
    Return a list of company names that are present in the financial database.
    Useful when the agent is not sure of the exact company identifier to use
    in subsequent calls.
    """
    rows = _query_db("SELECT DISTINCT company_name FROM company_net_revenue ORDER BY company_name;")
    return [r[0] for r in rows]


def get_available_years(company_name: str) -> List[int]:
    """
    Given a company name, return a sorted list of fiscal years for which net
    revenue information is available.
    """
    rows = _query_db(
        "SELECT year FROM company_net_revenue WHERE company_name = ? ORDER BY year;",
        (company_name,),
    )
    return [int(r[0]) for r in rows]


def get_net_revenue(company_name: str, year: int) -> float:
    """
    Retrieve the net revenue (in millions of USD) for the specified company and
    fiscal year.  Raises a ValueError if the data does not exist.
    """
    rows = _query_db(
        "SELECT net_revenue FROM company_net_revenue WHERE company_name = ? AND year = ?;",
        (company_name, year),
    )
    if not rows:
        raise ValueError(f"No net revenue data for {company_name} in {year}.")
    return float(rows[0][0])