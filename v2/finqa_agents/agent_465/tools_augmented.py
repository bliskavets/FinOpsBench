import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    """Return an immutable (read-only) connection to the augmented DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"The augmented synthetic DB was not found at {_DB_PATH.resolve()}"
        )
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Public tools (VISIBLE to the agent)
# ---------------------------------------------------------------------------

def list_plan_types() -> List[str]:
    """Return the full names of all benefit plan types that exist in the data-base.

    Example:
        >>> list_plan_types()
        ['qualified defined benefit pension plans',
         'retiree medical and life insurance plans',
         'supplemental executive retirement plan',
         'deferred compensation savings plan']
    """
    with _get_conn() as conn:
        cur = conn.execute("SELECT name FROM plan_types ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def filter_plan_names_by_keywords(keywords: List[str]) -> List[str]:
    """Return plan names that contain *all* supplied keywords (case-insensitive).

    Args:
        keywords: List of words that must each appear (in any order) in the
                  candidate plan name.
    Returns:
        List of matching plan names (could be empty).
    """
    kw_low = [k.lower() for k in keywords]
    matches = []
    for name in list_plan_types():
        low = name.lower()
        if all(k in low for k in kw_low):
            matches.append(name)
    return matches


# ---------------------------------------------------------------------------
# Period utilities
# ---------------------------------------------------------------------------

def list_all_period_labels() -> List[str]:
    """Return the text labels of *all* periods stored in the DB, ordered ASC."""
    with _get_conn() as conn:
        cur = conn.execute("SELECT label FROM periods ORDER BY start_year")
        return [r[0] for r in cur.fetchall()]


def get_period_metadata(label: str) -> Optional[Dict[str, int]]:
    """Return a dictionary with 'start_year' and 'end_year' for a period label.

    Args:
        label: Exact period label as stored in the DB (e.g. "2023_2027").
    Returns:
        {'start_year': int, 'end_year': int} or None if label does not exist.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT start_year, end_year FROM periods WHERE label = ?", (label,)
        )
        row = cur.fetchone()
        if row is None:
            return None
        return {"start_year": row[0], "end_year": row[1]}


def get_period_labels_between(start_year: int, end_year: int) -> List[str]:
    """Return all period *labels* whose coverage overlaps [start_year, end_year]."""
    if start_year > end_year:
        raise ValueError("start_year must be <= end_year")
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT label, start_year, end_year
            FROM periods
            WHERE NOT (end_year < ? OR start_year > ?)
            ORDER BY start_year
            """,
            (start_year, end_year),
        )
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Payment retrieval utilities
# ---------------------------------------------------------------------------

def get_payment_amount(plan_name: str, period_label: str) -> Optional[float]:
    """Return the (million-USD) payment amount for a plan & single period label."""
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT bpd.amount
            FROM benefit_payment_details bpd
            JOIN plan_types pt   ON pt.id   = bpd.plan_id
            JOIN periods     per ON per.id  = bpd.period_id
            WHERE pt.name = ? AND per.label = ?
            """,
            (plan_name, period_label),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_total_payment_for_plan(plan_name: str, period_labels: List[str]) -> float:
    """Sum payment amounts (in millions) for *all* specified period labels."""
    if not period_labels:
        return 0.0
    placeholders = ",".join(["?"] * len(period_labels))
    params = [plan_name] + period_labels
    with _get_conn() as conn:
        cur = conn.execute(
            f"""
            SELECT SUM(bpd.amount)
            FROM benefit_payment_details bpd
            JOIN plan_types pt   ON pt.id  = bpd.plan_id
            JOIN periods     per ON per.id = bpd.period_id
            WHERE pt.name = ? AND per.label IN ({placeholders})
            """,
            params,
        )
        row = cur.fetchone()
        return float(row[0] or 0.0)


# Convenience (but still two-hop capable):

def get_total_payment_for_plan_between_years(plan_name: str, start_year: int, end_year: int) -> float:
    """Aggregate payments for *all* periods that overlap the given year window."""
    labels = get_period_labels_between(start_year, end_year)
    return get_total_payment_for_plan(plan_name, labels)


# ---------------------------------------------------------------------------
# Distraction / decoy utilities (these do NOT help answer the question)
# ---------------------------------------------------------------------------

def get_plan_currency(plan_name: str) -> str:
    """Return the ISO currency code for the stored amounts of a plan (always USD).

    Exists solely to potentially distract the agent ‑ everyone loves FX rates!"""
    return "USD"


def get_random_financial_tip() -> str:
    """Return a random (hard-coded) financial wellness tip. Pure distraction."""
    return (
        "Tip: Diversification reduces unsystematic risk, but remember that all investments "
        "carry some level of uncertainty!"
    )
