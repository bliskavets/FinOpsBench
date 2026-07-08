import sqlite3
from typing import List

# Path to the SQLite database produced by synthetic_db_generator_augmented.py
DB_PATH = "synthetic_finance.db"


def _run_query(sql: str, params: tuple = ()) -> List[tuple]:
    """Internal helper: execute *sql* with *params* and return fetched rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
#  Primary tools that can be chained together to compute the desired answer
# ---------------------------------------------------------------------------

def fetch_shareholder_return_event_ids(year: int) -> List[int]:
    """Return IDs of events classified as *shareholder_return* in *year*.

    These IDs can be fed into downstream tools to inspect sub-categories and
    associated cash transactions.
    """
    rows = _run_query(
        """
        SELECT id
          FROM financial_events
         WHERE year = ? AND category = 'shareholder_return';
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_event_subcategory(event_id: int) -> str:
    """Return the sub-category label (e.g. *dividends*) for *event_id*."""
    rows = _run_query("SELECT subcategory FROM financial_events WHERE id = ?;", (event_id,))
    if not rows:
        raise ValueError(f"Event id {event_id} not found in financial_events table")
    return rows[0][0]


def get_cash_total_for_event_direction(event_id: int, direction: str = "outflow") -> float:
    """Return signed cash total for *event_id* filtered by *direction*.

    The *cash_transactions* table stores **absolute** values.  This helper
    converts them to signed form:  *outflow* ⇒ negative, *inflow* ⇒ positive.
    If multiple rows match, their amounts are summed.
    """
    if direction not in {"outflow", "inflow"}:
        raise ValueError("direction must be either 'outflow' or 'inflow'")
    rows = _run_query(
        """
        SELECT amount
          FROM cash_transactions
         WHERE event_id = ? AND direction = ?;
        """,
        (event_id, direction),
    )
    if not rows:
        raise ValueError(
            f"No cash_transactions rows for event {event_id} with direction {direction}"
        )
    total_abs = sum(r[0] for r in rows)
    return -total_abs if direction == "outflow" else total_abs


# ---------------------------------------------------------------------------
#  Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def list_event_ids_for_year(year: int) -> List[int]:
    """Return *all* event IDs (any category) recorded for *year*."""
    rows = _run_query("SELECT id FROM financial_events WHERE year = ?;", (year,))
    return [r[0] for r in rows]


def fetch_operational_event_ids(year: int) -> List[int]:
    """Return event IDs whose *category* is 'operation' (e.g. net income)."""
    rows = _run_query(
        "SELECT id FROM financial_events WHERE year = ? AND category = 'operation';",
        (year,),
    )
    return [r[0] for r in rows]


def get_sum_cash_outflows_for_year(year: int) -> float:
    """Return total cash *outflows* across **all** events in *year* (signed negative).

    This aggregated figure mixes shareholder returns with operational and OCI
    cash uses, and therefore may not correspond to the metric requested in a
    question.
    """
    rows = _run_query(
        """
        SELECT ct.amount
          FROM cash_transactions ct
          JOIN financial_events fe ON fe.id = ct.event_id
         WHERE fe.year = ? AND ct.direction = 'outflow';
        """,
        (year,),
    )
    return -sum(r[0] for r in rows)