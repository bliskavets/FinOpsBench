import sqlite3
from typing import List, Tuple, Union

"""
Augmented toolset that exposes **only high-level, business-style helpers** rather than raw SQL.
Multiple hops are intentionally required to reach the figures that matter for the final
question (Intel operating cash-flow 2013 vs 2012).
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Union[int, str, None]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def _fetch_all(query: str, params: Tuple = tuple()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Tools available to the agent (PUBLIC)
# ---------------------------------------------------------------------------

def list_company_names() -> List[str]:
    """Return the list of all company names present in the database."""
    rows = _fetch_all("SELECT name FROM company ORDER BY name;", tuple())
    return [r[0] for r in rows]


def get_company_id_by_name(name: str) -> int:
    """Translate a company name to its internal numeric identifier."""
    cid = _fetch_one("SELECT id FROM company WHERE name = ?;", (name,))
    if cid is None:
        raise ValueError(f"Company '{name}' not found")
    return int(cid)


def get_cash_flow_statement_id(company_id: int, year: int) -> int:
    """Return the cash-flow statement id for the given company and fiscal year."""
    sid = _fetch_one(
        "SELECT id FROM cash_flow_statement WHERE company_id = ? AND year = ?;",
        (company_id, year),
    )
    if sid is None:
        raise ValueError(f"No statement for company_id={company_id}, year={year}")
    return int(sid)


def get_cash_flow_item_amount_millions(statement_id: int, category: str) -> int:
    """Return the amount (in millions) for the specified category within a statement."""
    amt = _fetch_one(
        "SELECT amount_million FROM cash_flow_item WHERE statement_id = ? AND category = ?;",
        (statement_id, category),
    )
    if amt is None:
        raise ValueError(
            f"Category '{category}' not found for statement_id={statement_id}")
    return int(amt)

# ----- Convenience math / formatting helpers --------------------------------

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Compute percentage change from old to new value (positive => increase)."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when calculating percentage change")
    return (new_value - old_value) / old_value * 100.0


def format_percentage_rounded(value: float) -> str:
    """Round a numeric percentage to whole number and append a '%' sign."""
    return f"{round(value)}%"

# ----- Distractor / supplementary tools (agent may decide to use or ignore) --

def get_total_net_change_in_cash(company_name: str, year: int) -> int:
    """Return the net_change_in_cash figure for a company/year (mostly irrelevant)."""
    cid = get_company_id_by_name(company_name)
    sid = get_cash_flow_statement_id(cid, year)
    return get_cash_flow_item_amount_millions(sid, "net_change_in_cash")


def get_random_company_operating_cash_flow(year: int) -> int:
    """Pick an arbitrary company (non-deterministic) and return its operating cash-flow for the year."""
    import random
    names = list_company_names()
    if not names:
        raise ValueError("No companies in database")
    company_name = random.choice(names)
    cid = get_company_id_by_name(company_name)
    sid = get_cash_flow_statement_id(cid, year)
    return get_cash_flow_item_amount_millions(sid, "operating_activities")