import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
Augmented Tooling Layer
-----------------------
A collection of high-level helper functions ("tools") that sit on top of the
augmented synthetic_finance.db produced by *synthetic_db_generator_augmented.py*.
Each callable below is intended to be discoverable/usable by an external agent.
The agent **must** rely exclusively on these abstractions; it cannot issue raw
SQL.

Design goals
============
1. Multi-hop discovery path  – the critical fact (2008 vs. 2007 net-revenue
   growth for *Entergy Mississippi, Inc.*) is *reachable* but not trivial. The
   agent must:
      • discover the company name among many,
      • identify the relevant metric ("net_revenue"),
      • inspect available fiscal years,
      • fetch two individual metric values, then
      • compute the percentage change.
2. Distraction / trap surface – extra tools return perfectly valid but
   irrelevant data so a poorly-devised policy may chase the wrong path.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper(s) – NOT exported
# ---------------------------------------------------------------------------

def _get_conn():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database expected at {DB_PATH.resolve()} – generate it first via"
            " synthetic_db_generator_augmented.py."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tool: list all companies
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return an alphabetically-sorted list of all companies in the database."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM company ORDER BY name ASC")
        return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# Public tool: enumerate metrics available for a given company
# ---------------------------------------------------------------------------

def list_metrics_for_company(company_name: str) -> List[str]:
    """Return distinct financial metrics recorded for *company_name*."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT m.name
            FROM metric_value mv
            JOIN company c  ON c.id  = mv.company_id
            JOIN metric  m  ON m.id  = mv.metric_id
            WHERE c.name = ?
            ORDER BY m.name
            """,
            (company_name,),
        )
        return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# Public tool: list fiscal years for which *metric_name* exists for company
# ---------------------------------------------------------------------------

def list_years_for_metric(company_name: str, metric_name: str) -> List[int]:
    """Return ascending years where *company_name* has *metric_name* values."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fy.year
            FROM metric_value mv
            JOIN company     c  ON c.id  = mv.company_id
            JOIN metric      m  ON m.id  = mv.metric_id
            JOIN fiscal_year fy ON fy.id = mv.year_id
            WHERE c.name = ? AND m.name = ?
            ORDER BY fy.year
            """,
            (company_name, metric_name),
        )
        return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# Public tool: fetch a *single* metric value
# ---------------------------------------------------------------------------

def fetch_metric_value(company_name: str, metric_name: str, year: int) -> float:
    """Return the *amount_millions* for a specific (company, metric, year)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT mv.amount_millions
            FROM metric_value mv
            JOIN company     c  ON c.id  = mv.company_id
            JOIN metric      m  ON m.id  = mv.metric_id
            JOIN fiscal_year fy ON fy.id = mv.year_id
            WHERE c.name = ? AND m.name = ? AND fy.year = ?
            """,
            (company_name, metric_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data for {company_name} – {metric_name} – {year} in DB."
            )
        return float(row[0])

# ---------------------------------------------------------------------------
# Public tool: compute percentage change between two numeric values
# ---------------------------------------------------------------------------

def compute_percentage_change(previous: float, current: float, rounding: int = 1) -> str:
    """Return percentage change from *previous* ➜ *current* rounded as X.Y%."""
    if previous == 0:
        raise ZeroDivisionError("Previous value is zero – cannot compute change.")
    factor = 10 ** rounding
    pct = (current - previous) / previous * 100.0
    pct = (int(pct * factor + 0.5)) / factor  # classic round-half-away-from-zero
    return f"{pct:.{rounding}f}%"

# ---------------------------------------------------------------------------
# Distraction tool: average metric over years (rarely useful here)
# ---------------------------------------------------------------------------

def average_metric(company_name: str, metric_name: str) -> float:
    """Return the arithmetic mean of *metric_name* for *company_name* across ALL years."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(mv.amount_millions)
            FROM metric_value mv
            JOIN company c  ON c.id  = mv.company_id
            JOIN metric  m  ON m.id  = mv.metric_id
            WHERE c.name = ? AND m.name = ?
            """,
            (company_name, metric_name),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("Requested average could not be computed – check inputs.")
        return float(row[0])

# ---------------------------------------------------------------------------
# Registry (what external agent sees)
# ---------------------------------------------------------------------------
__all__ = [
    "list_companies",
    "list_metrics_for_company",
    "list_years_for_metric",
    "fetch_metric_value",
    "compute_percentage_change",
    "average_metric",  # intentionally misleading / rarely needed
]
