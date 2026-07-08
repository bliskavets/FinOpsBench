import sqlite3
from pathlib import Path
from typing import List, Dict

_DB_PATH = Path("synthetic_finance.db")


def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper that runs a read-only query against the SQLite DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found. Make sure to run the "
            "synthetic_db_generator.py script first."
        )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Exposed tools (these will be visible to the agent)
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all fiscal years for which re-insurance premium information exists."""
    rows = _run_query("SELECT year FROM reinsurance_premiums ORDER BY year DESC")
    return [r[0] for r in rows]


def get_ceded_premiums(year: int) -> int:
    """Return the dollar amount of premiums *ceded* to other companies for the given year."""
    rows = _run_query(
        "SELECT ceded_amount FROM reinsurance_premiums WHERE year = ?", (year,)
    )
    if not rows:
        raise ValueError(f"Year {year} not found in ceded premiums table.")
    return rows[0][0]


def get_assumed_premiums(year: int) -> int:
    """Return the dollar amount of premiums *assumed* from other companies for the given year."""
    rows = _run_query(
        "SELECT assumed_amount FROM reinsurance_premiums WHERE year = ?", (year,)
    )
    if not rows:
        raise ValueError(f"Year {year} not found in assumed premiums table.")
    return rows[0][0]


# A convenience tool that gives a small piece of contextual information; it is *not* strictly
# necessary to solve the task but can be used by a reasoning agent.

def describe_metric(metric: str) -> str:
    """Provide a short human-readable description of a financial metric name.

    Currently supported metric values: 'ceded', 'assumed'.
    """
    metric = metric.lower().strip()
    explanations: Dict[str, str] = {
        "ceded": (
            "Premiums that the company has transferred to (ceded to) other insurance or "
            "re-insurance companies in exchange for risk mitigation."
        ),
        "assumed": (
            "Premiums that the company has taken on (assumed from) other insurers, thus "
            "accepting additional risk in return for premium income."
        ),
    }
    if metric not in explanations:
        raise ValueError("Unsupported metric name. Use 'ceded' or 'assumed'.")
    return explanations[metric]
