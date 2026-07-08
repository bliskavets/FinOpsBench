import sqlite3
from typing import List, Tuple

"""
Augmented tool-set that sits on top of the *augmented* SQLite database
created by `synthetic_db_generator_augmented.py`.

The information needed to rebuild the total loan-portfolio size for a
snapshot date is scattered across three tables:

1. loan_component_meta      – (component_code, component_name)
2. loan_component_balance   – (snapshot_date, component_code, balance_billion)
3. loan_component_share     – (snapshot_date, component_code, share_percent)

The tools below deliberately expose only small, well-scoped pieces of
information so that an agent has to compose several calls – and a bit of
arithmetic – to reach the final answer.  A few additional, distraction
or convenience tools are included to enlarge the search space.
"""

DB_PATH = "synthetic_finance.db"  # default path expected by evaluation harness

# ---------------------------------------------------------------------------
# Low-level helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _query_single(
    sql: str, params: Tuple = ()
):
    """Run a parameterised query that is expected to return **exactly one** row
    with one column.  Return the single scalar value.  Raise `ValueError`
    if no row exists.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError("No data found for the specified query parameters.")
    return row[0]


def _query_rows(sql: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools (each function is intended to be visible to the agent)
# ---------------------------------------------------------------------------


def list_component_codes() -> List[str]:
    """Return a list of **all** component codes that exist in the database.
    Useful if the agent wants to inspect which building blocks make up the
    loan portfolio at any snapshot date.
    """
    rows = _query_rows("SELECT component_code FROM loan_component_meta ORDER BY component_code;")
    return [r[0] for r in rows]


def get_component_name(component_code: str) -> str:
    """Translate a component code (e.g. "HELOC") into its human-readable name.
    This is mostly cosmetic but can help an agent verify it is looking at
    the right type of loan.
    """
    return _query_single(
        "SELECT component_name FROM loan_component_meta WHERE component_code = ?;",
        (component_code,),
    )


def get_component_balance_billion(snapshot_date: str, component_code: str) -> float:
    """Return the **balance** (in billions) for the given component at the
    specified snapshot date (ISO format YYYY-MM-DD).  Raises if no data
    exists.
    """
    return float(
        _query_single(
            """
            SELECT balance_billion
            FROM loan_component_balance
            WHERE snapshot_date = ? AND component_code = ?;
            """,
            (snapshot_date, component_code),
        )
    )


def get_component_share_percent(snapshot_date: str, component_code: str) -> float:
    """Return the **share-percentage** that the component represents of the
    *total* loan portfolio at the given snapshot date.
    """
    return float(
        _query_single(
            """
            SELECT share_percent
            FROM loan_component_share
            WHERE snapshot_date = ? AND component_code = ?;
            """,
            (snapshot_date, component_code),
        )
    )


def compute_total_portfolio(balance_billion: float, share_percent: float) -> float:
    """Given a balance (in billions) that accounts for *share_percent* % of the
    overall portfolio, compute and return the **total** portfolio size in
    billions.

    Formula:  total = balance / (share_percent / 100)
    """
    if share_percent == 0:
        raise ValueError("share_percent can not be zero when computing total portfolio size.")
    return balance_billion / (share_percent / 100.0)

# ---------------------------------------------------------------------------
# Additional convenience / distraction tools
# ---------------------------------------------------------------------------


def get_snapshot_total_via_sum(snapshot_date: str) -> float:
    """Return the total portfolio size for *snapshot_date* by summing balances
    of **all** components.  This provides a potential one-hop shortcut, but
    an agent first has to *discover* this tool.
    """
    rows = _query_rows(
        "SELECT balance_billion FROM loan_component_balance WHERE snapshot_date = ?;",
        (snapshot_date,),
    )
    if not rows:
        raise ValueError(f"No balance data for snapshot {snapshot_date}.")
    return sum(r[0] for r in rows)


def get_top_components_by_share(snapshot_date: str, top_n: int = 3) -> List[Tuple[str, float]]:
    """Return the *top_n* components (code, share_percent) sorted descending
    by share.  Helpful, yet not strictly required, when an agent wants to
    identify the major building blocks of the portfolio.
    """
    rows = _query_rows(
        """
        SELECT component_code, share_percent
        FROM loan_component_share
        WHERE snapshot_date = ?
        ORDER BY share_percent DESC
        LIMIT ?;
        """,
        (snapshot_date, top_n),
    )
    return [(row[0], float(row[1])) for row in rows]
