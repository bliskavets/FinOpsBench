import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

_DB_PATH = Path("synthetic_finance.db")


def _get_conn():
    """Return a fresh connection to the synthetic finance SQLite DB.

    All helpers open a *read-only* connection each time they are invoked so that
    they remain fully stateless from the point-of-view of the calling agent.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic finance database was not found. Expected at: " f"{_DB_PATH.resolve()}"
        )
    # URI mode with immutable=1 guarantees the DB will never be mutated by the tools.
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Human-facing tool functions (the agent will see exactly these signatures and
# docstrings).  Keep them simple and composable so that multi-hop reasoning is
# encouraged.
# ---------------------------------------------------------------------------

def list_plan_types() -> List[str]:
    """Return all available benefit plan type names.

    Example:
        >>> list_plan_types()
        ['qualified defined benefit pension plans',
         'retiree medical and life insurance plans']
    """
    with _get_conn() as conn:
        cur = conn.execute("SELECT name FROM plan_types ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_payment_amount(plan_name: str, year_label: str) -> Optional[float]:
    """Return the benefit payment *amount (in millions)* for a specific plan and year label.

    Args:
        plan_name: Full name of the benefit plan as obtained via `list_plan_types`.
        year_label: Either a single year like "2018" or an exact range label such
            as "2023_2027".
    Returns:
        The monetary amount in millions, or `None` if no matching record exists.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT bp.amount
            FROM benefit_payments bp
            JOIN plan_types pt ON pt.id = bp.plan_id
            WHERE pt.name = ? AND bp.year_label = ?
            """,
            (plan_name, year_label),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_total_payments_between(plan_name: str, start_year: int, end_year: int) -> float:
    """Aggregate (sum) benefit payments for *all* year labels whose covered period
    falls within the inclusive range [start_year, end_year].

    The helper understands two kinds of `year_label`s stored in the DB:
      * A single year, e.g. "2021"
      * A contiguous range encoded as "YYYY_YYYY", e.g. "2023_2027" (which means
        the full period 2023-2027 inclusive).

    Any label that overlaps the queried interval contributes its full amount to
    the total.  This gives agents a way to retrieve the large multi-year bucket
    ("2023_2027") without knowing its exact text in advance.
    """
    def _label_overlaps(label: str) -> bool:
        if "_" in label:  # range bucket like 2023_2027
            y0, y1 = map(int, label.split("_"))
            return not (y1 < start_year or y0 > end_year)
        else:  # single year
            y = int(label)
            return start_year <= y <= end_year

    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT bp.year_label, bp.amount
            FROM benefit_payments bp
            JOIN plan_types pt ON pt.id = bp.plan_id
            WHERE pt.name = ?
            """,
            (plan_name,),
        )
        total = 0.0
        for yr_lbl, amt in cur.fetchall():
            if _label_overlaps(yr_lbl):
                total += amt
        return total
