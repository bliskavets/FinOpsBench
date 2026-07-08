import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # Path written by synthetic_db_generator_augmented.py


def _get_connection():
    """Return a read-only SQLite connection to the augmented synthetic DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#  BASIC DISCOVERY TOOLS
# ---------------------------------------------------------------------------

def list_available_report_dates() -> List[str]:
    """Return all report dates (ISO YYYY-MM-DD) for which AOCI data exist,
    sorted chronologically.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT report_date FROM report_dates ORDER BY report_date ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def list_components_for_date(report_date: str) -> List[str]:
    """Return the set of component codes that have a balance recorded on the
    specified report date.
    """
    sql = (
        """
        SELECT DISTINCT acb.component_code
        FROM aoci_component_balances AS acb
        JOIN report_dates        AS rd  ON rd.id = acb.report_date_id
        WHERE rd.report_date = ?
        ORDER BY acb.component_code ASC;
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (report_date,))
        rows = cur.fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
#  COMPONENT-LEVEL LOOK-UP TOOLS
# ---------------------------------------------------------------------------

def get_component_balance(report_date: str, component_code: str) -> int:
    """Return the balance (in millions USD) for the given component on the
    specified report date.
    """
    sql = (
        """
        SELECT acb.balance
        FROM aoci_component_balances AS acb
        JOIN report_dates        AS rd  ON rd.id = acb.report_date_id
        WHERE rd.report_date = ?
          AND acb.component_code = ?;
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (report_date, component_code))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No balance found for component {component_code} on date {report_date}."
            )
    return row[0]


def get_component_description(component_code: str) -> str:
    """Return the human-readable description of a component code (distractor
    helper; *not* essential for solving the main task)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT description FROM component_codes WHERE component_code = ?;",
            (component_code,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown component code: {component_code}")
    return row[0]


# ---------------------------------------------------------------------------
#  OPTIONAL AGGREGATION TOOL (agent may or may not use it)
# ---------------------------------------------------------------------------

def sum_component_balances(report_date: str, component_codes: List[str]) -> int:
    """Return the sum of balances for the provided *subset* of component codes
    on the specified report date.  This is a convenience wrapper; an agent
    can achieve the same by repeatedly calling `get_component_balance` and
    summing locally.  Requiring the caller to pass the list of components
    prevents a one-shot shortcut revealing the grand total without some prior
    discovery of which components exist.
    """
    if not component_codes:
        raise ValueError("component_codes list must not be empty")

    placeholders = ",".join(["?"] * len(component_codes))
    sql = (
        f"""
        SELECT SUM(acb.balance)
        FROM aoci_component_balances AS acb
        JOIN report_dates        AS rd  ON rd.id = acb.report_date_id
        WHERE rd.report_date = ?
          AND acb.component_code IN ({placeholders});
        """
    )
    params = [report_date] + list(component_codes)

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
    return row[0] if row and row[0] is not None else 0
