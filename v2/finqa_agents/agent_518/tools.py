import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed to the agent directly)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper to run a read-only query against the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def search_plan_by_keyword(keyword: str) -> List[Tuple[int, str]]:
    """Return (plan_id, plan_name) tuples whose name contains *keyword* (case-insensitive).

    Useful when the agent only remembers a fragment of the formal plan name
    and needs to discover the exact database identifier before digging deeper.
    """
    like_pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        """
        SELECT plan_id, plan_name
        FROM plans
        WHERE lower(plan_name) LIKE ?
        ORDER BY plan_id;
        """,
        (like_pattern,),
    )
    return rows


def get_liabilities_by_plan_id(plan_id: int) -> List[Dict[str, float]]:
    """Given a *plan_id*, return a list of dicts describing liability figures.

    Each dict has the keys:
      - reference_tag: a text label such as "acquisition_date" or "2008-12-31"
      - amount_mil:   the liability amount in millions of dollars (float)

    This tool allows the agent to look up *all* recorded liabilities for a
    specific plan once the identifier is known.
    """
    rows = _fetchall(
        """
        SELECT reference_tag, amount_mil
        FROM plan_liabilities
        WHERE plan_id = ?
        ORDER BY reference_tag;
        """,
        (plan_id,),
    )
    return [{"reference_tag": tag, "amount_mil": amt} for tag, amt in rows]

# A small registry that some agent frameworks expect
TOOLS = {
    "search_plan_by_keyword": search_plan_by_keyword,
    "get_liabilities_by_plan_id": get_liabilities_by_plan_id,
}