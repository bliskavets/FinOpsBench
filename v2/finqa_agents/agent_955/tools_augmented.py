import sqlite3
from pathlib import Path
from typing import List, Dict

"""
A richer collection of tools built on top of the *augmented* synthetic database.
The schema (see synthetic_db_generator_augmented.py) is deliberately more
normalized and noisy than the minimal version.  Agents are NOT allowed to talk
SQL – they must reason via the abstractions provided here.

Key schema recap
================
companies(id, name)
metrics(id, name, category)
financials(company_id, metric_id, year, value)

High-level design goals
-----------------------
1.  Make the correct solution reachable but multi-step (≥2 hops).
2.  Expose some potentially distracting helpers so that the agent must choose
    the correct ones.
3.  Maintain human-legible docstrings so that an LLM can understand each tool.
"""

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

###############################################################################
# Internal helpers – not exposed to the agent                                 #
###############################################################################

def _get_conn():
    return sqlite3.connect(_DB_PATH)


def _get_company_id(cur: sqlite3.Cursor, company_name: str) -> int:
    cur.execute("SELECT id FROM companies WHERE name = ?", (company_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return int(row[0])


def _get_metric_id(cur: sqlite3.Cursor, metric_name: str) -> int:
    cur.execute("SELECT id FROM metrics WHERE name = ?", (metric_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return int(row[0])


def _fetch_metric_value(company_name: str, metric_name: str, year: int) -> float:
    """Low-level accessor used by multiple public tools."""
    conn = _get_conn()
    cur = conn.cursor()
    c_id = _get_company_id(cur, company_name)
    m_id = _get_metric_id(cur, metric_name)
    cur.execute(
        """
        SELECT value
          FROM financials
         WHERE company_id = ? AND metric_id = ? AND year = ?
        """,
        (c_id, m_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No value for {metric_name!r} ({year}) for company {company_name!r}."
        )
    return float(row[0])

###############################################################################
# Public tools – visible to the agent                                         #
###############################################################################

def list_companies() -> List[str]:
    """Return the names of all companies available in the database."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM companies ORDER BY name")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def list_metrics() -> List[str]:
    """Return all metric names (across categories)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name")
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


def list_metrics_by_category(category: str) -> List[str]:
    """Return metric names that belong to a given category (e.g. 'profitability')."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM metrics WHERE category = ? ORDER BY name", (category,)
    )
    res = [row[0] for row in cur.fetchall()]
    conn.close()
    return res


def get_metric_value(company_name: str, metric_name: str, year: int) -> float:
    """Generic accessor for a single (company, metric, year) numeric value."""
    return _fetch_metric_value(company_name, metric_name, year)


def get_industry_segment_operating_profit(company_name: str, year: int) -> float:
    """Shortcut for the frequently requested metric *industry segment operating profits*."""
    metric = "industry segment operating profits"
    return get_metric_value(company_name, metric, year)


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Compute percentage change ((new - old) / old) * 100.
    Returns a signed float.  Caller is responsible for formatting / rounding."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, nearest: int = 1) -> str:
    """Round *value* to the nearest integer (or nearest=*n*) and append a % sign."""
    rounded = int(round(value / nearest) * nearest)
    return f"{rounded}%"

###############################################################################
# Self-test (optional)                                                        #
###############################################################################
if __name__ == "__main__":
    ip_2004 = get_industry_segment_operating_profit("International Paper", 2004)
    ip_2005 = get_industry_segment_operating_profit("International Paper", 2005)
    pct = calculate_percentage_change(ip_2005, ip_2004)
    print("2004:", ip_2004, "| 2005:", ip_2005, "| Δ%:", format_percentage(pct))
