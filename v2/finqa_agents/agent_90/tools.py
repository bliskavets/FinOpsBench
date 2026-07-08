import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple

# All tools interact with the local SQLite database that was created by
# `synthetic_db_generator.py`.  The database file is expected to sit next to
# the tool code (or the working directory when the agent is executed).
DB_FILE = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – *not* exposed as a tool
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple) -> List[Tuple]:
    """Execute *sql* with *params* against the finance database and return rows."""
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def fetch_receivable_for_year(company: str, year: int) -> int:
    """
    Return the receivables from the money pool (in thousands of dollars)
    for the specified *company* and *year*.
    Example usage:
        >>> fetch_receivable_for_year("Entergy New Orleans", 2016)
        14215
    """
    rows = _run_query(
        """
        SELECT receivable_thousands
        FROM money_pool_receivables
        WHERE company = ? AND year = ?
        """,
        (company, year),
    )
    if not rows:
        raise ValueError(f"No receivable record found for {company} in {year}.")
    # Primary key guarantees single row
    return rows[0][0]

# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_receivables_timeline(company: str) -> List[Dict[str, int]]:
    """
    Return the full timeline of money-pool receivables for *company* as a list
    sorted by year ascending.  Each element is a dict: {"year": int, "amount": int}
    Example (truncated):
        >>> get_receivables_timeline("Entergy New Orleans")
        [{'year': 2013, 'amount': 4737}, {'year': 2014, 'amount': 442}, ...]
    """
    rows = _run_query(
        """
        SELECT year, receivable_thousands
        FROM money_pool_receivables
        WHERE company = ?
        ORDER BY year ASC
        """,
        (company,),
    )
    return [{"year": y, "amount": a} for y, a in rows]

# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """
    Return a list of all companies for which money-pool receivable information
    exists in the database.
    """
    rows = _run_query(
        """
        SELECT DISTINCT company FROM money_pool_receivables ORDER BY company ASC
        """,
        tuple(),
    )
    return [r[0] for r in rows]
