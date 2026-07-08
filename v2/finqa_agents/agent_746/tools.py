import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Utility (internal – NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _open_conn():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' does not exist. Make sure to run the "
            "synthetic_db_generator.py script first."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tools – these are the functions an agent can call.
# Each carries a short natural-language docstring so the LLM knows when to
# employ the tool.  All of them return ONLY Python primitives (str / int / list)
# so that they are JSON-serialisable and easy to inspect.
# ---------------------------------------------------------------------------

def get_group_current_share_count() -> int:
    """
    Return the number of common-stock shares currently reported as owned by
    all executive officers and directors as a single group (the figure shown
    in the ownership table – it does NOT include any unvested RSUs).
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT current_shares
        FROM executive_group_shares
        WHERE description LIKE 'All current executive officers%'
        LIMIT 1;
        """
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Base share count for the executive group not found in DB.")
    return int(row[0])


def list_people_with_unvested_rsus() -> List[str]:
    """
    Return a list with the names of every person who has unvested Restricted
    Stock Units (RSUs) that were excluded from the current ownership table.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT person_name FROM unvested_rsus ORDER BY person_name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_unvested_rsus_for_person(person_name: str) -> int:
    """
    Given an individual’s name, return the number of that person’s unvested RSUs
    that were excluded from the reported share count.  If the person is not
    present in the database, the function returns 0.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rsus_excluded
        FROM unvested_rsus
        WHERE person_name = ?
        LIMIT 1;
        """,
        (person_name, ),
    )
    row = cur.fetchone()
    conn.close()
    return int(row[0]) if row else 0
