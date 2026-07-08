import os
import sqlite3
from typing import List, Dict

# ---------------------------------------------------------------------------
# High-level helper that yields a live connection to the synthetic database
# every time a tool is invoked.  The DB file location is taken from the
# environment variable `SYNTHETIC_FINANCE_DB` if present, otherwise the
# default name produced by `synthetic_db_generator.py` is used.
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    db_path = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# TOOL 1 ─ list_plan_categories()
# ---------------------------------------------------------------------------

def list_plan_categories() -> List[str]:
    """Return the names of all equity-plan categories that exist in the system.

    Example usage:
        >>> list_plan_categories()
        ["equity compensation plans approved by security holders", ...]
    """
    with _get_conn() as conn:
        cur = conn.execute("SELECT plan_category FROM equity_plans;")
        rows = cur.fetchall()
    # Flatten the list of tuples → list[str]
    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
# TOOL 2 ─ get_plan_security_counts(plan_category)
# ---------------------------------------------------------------------------

def get_plan_security_counts(plan_category: str) -> Dict[str, int]:
    """Given a plan category, fetch how many securities are *to be issued* and
    how many remain available for future issuance.

    Returns a dict with keys:
        "issued"    – int, number of securities to be issued upon exercise
        "remaining" – int, number of securities still available
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT securities_to_be_issued, securities_remaining
            FROM   equity_plans
            WHERE  plan_category = ?;
            """,
            (plan_category,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown plan category: {plan_category!r}")
    issued, remaining = row
    return {"issued": issued, "remaining": remaining}


# ---------------------------------------------------------------------------
# TOOL 3 ─ calculate_issued_portion(issued, remaining)
# ---------------------------------------------------------------------------

def calculate_issued_portion(issued: int, remaining: int) -> str:
    """Compute the percentage of securities that are already issued.

    The returned string is formatted with one decimal place followed by a
    percent sign, e.g. "29.1%".
    """
    total = issued + remaining
    if total == 0:
        return "0.0%"  # Degenerate edge case – shouldn't happen here
    portion = round((issued / total) * 100, 1)
    return f"{portion}%"