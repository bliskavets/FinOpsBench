import os
import sqlite3
from typing import List, Dict, Union, Tuple

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# The tests will make sure the SQLite DB exists at this exact path before the
# tools are invoked.  You are free to change the environment variable in your
# own experiments, but keep the default as required by the evaluation suite.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the synthetic finance DB."""
    # `mode=ro` ensures the tool layer can **never** modify the database – it
    # becomes physically impossible because SQLite will raise `OperationalError`
    # for any write attempt.
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# TOOL 1 ──────────────────────────────────────────────────────────────────────
#   list_period_labels()
# ---------------------------------------------------------------------------

def list_period_labels() -> List[str]:
    """Return all *period labels* that exist in the `period` table.

    A *period label* is the textual identifier disclosed by the company – for
    example "fiscal 2012 december 2011" – and serves as the primary handle for
    downstream tools.
    """
    query = "SELECT period_label FROM period ORDER BY period_end"
    with _get_connection() as conn:
        cur = conn.execute(query)
        rows = cur.fetchall()
    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
# TOOL 2 ──────────────────────────────────────────────────────────────────────
#   list_metric_names_for_period(period_label)
# ---------------------------------------------------------------------------

def list_metric_names_for_period(period_label: str) -> List[str]:
    """Return the set of *metric names* stored for the given period.

    The database stores period metrics in a *long* format to increase the hop
    count.  A typical metric name for this scenario is
    "effective_price_per_share".
    """
    sql = (
        "SELECT DISTINCT metric_name "
        "FROM period_metric m "
        "JOIN period p ON p.period_id = m.period_id "
        "WHERE p.period_label = ?"
    )
    with _get_connection() as conn:
        cur = conn.execute(sql, (period_label,))
        rows = cur.fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# TOOL 3 ──────────────────────────────────────────────────────────────────────
#   get_metric_value(period_label, metric_name)
# ---------------------------------------------------------------------------

def get_metric_value(period_label: str, metric_name: str) -> Union[float, None]:
    """Return the *numeric* value for the requested metric.

    Parameters
    ----------
    period_label : str
        The textual identifier for the period (obtainable via
        `list_period_labels`).
    metric_name : str
        The exact metric name – use `list_metric_names_for_period` if you are
        unsure which names are available.

    Returns
    -------
    float | None
        The metric value or *None* if (period, metric) is not found.
    """
    sql = (
        "SELECT metric_val "
        "FROM period_metric m "
        "JOIN period p ON p.period_id = m.period_id "
        "WHERE p.period_label = ? AND m.metric_name = ?"
    )
    with _get_connection() as conn:
        cur = conn.execute(sql, (period_label, metric_name))
        row = cur.fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# TOOL 4 ──────────────────────────────────────────────────────────────────────
#   calculate_percentage_change(old_price, new_price, decimal_places=1)
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_price: float, new_price: float, decimal_places: int = 1) -> str:
    """Return a human-readable percentage change string.

    Example
    -------
    >>> calculate_percentage_change(100, 125.5)
    '25.5%'
    """
    if old_price == 0:
        raise ValueError("old_price must be non-zero to compute percentage change.")
    change = (new_price - old_price) / old_price * 100
    rounded = round(change, decimal_places)
    return f"{rounded}%"


# ---------------------------------------------------------------------------
# The following tools are *tangential* to the task and serve as decoys.  They
# increase the branching factor of the action space and should be ignored by a
# well-designed reasoning chain – yet they are fully functional.
# ---------------------------------------------------------------------------

# TOOL 5 ──────────────────────────────────────────────────────────────────────
#   list_share_repurchase_programs()
# ---------------------------------------------------------------------------

def list_share_repurchase_programs() -> List[Dict[str, Union[str, float]]]:
    """Return all share repurchase program announcements (decoy)."""
    sql = "SELECT announced_on, auth_amount FROM share_repurchase_program ORDER BY announced_on"
    with _get_connection() as conn:
        cur = conn.execute(sql)
        rows = cur.fetchall()
    return [
        {"announced_on": r[0], "authorized_amount_billions": r[1]}
        for r in rows
    ]


# TOOL 6 ──────────────────────────────────────────────────────────────────────
#   get_authorized_amount_after(date_iso)
# ---------------------------------------------------------------------------

def get_authorized_amount_after(date_iso: str) -> List[Tuple[str, float]]:
    """Return all repurchase programs announced *after* the specified date (decoy)."""
    sql = (
        "SELECT announced_on, auth_amount "
        "FROM share_repurchase_program "
        "WHERE announced_on > ? ORDER BY announced_on"
    )
    with _get_connection() as conn:
        cur = conn.execute(sql, (date_iso,))
        rows = cur.fetchall()
    return [(r[0], r[1]) for r in rows]
