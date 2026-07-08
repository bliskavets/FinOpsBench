import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path("synthetic_finance.db")

######################################################################
# Utility layer (internal)
######################################################################

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the synthetic finance database and return
    all fetched rows. This helper is *not* exposed to the agent – the
    high-level wrappers below constitute the public tool surface.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected sqlite database at {DB_PATH.absolute()} – did you run the "
            f"synthetic_db_generator.py script already?"
        )
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

######################################################################
# Public tools (exposed to the agent)
######################################################################

def list_available_metrics() -> List[str]:
    """Return all distinct metric names that exist in the database.

    Example: ["proceeds from new securitizations", "cash flows received on ..."]
    """
    rows = _run_query("SELECT DISTINCT metric_name FROM cash_flow_metrics ORDER BY metric_name")
    return [r[0] for r in rows]


def get_years_for_metric(metric_name: str) -> List[int]:
    """Given a metric name (case-insensitive), return the years for which the
    database contains values – sorted ascending.
    """
    rows = _run_query(
        """
        SELECT DISTINCT yr FROM cash_flow_metrics
        WHERE LOWER(metric_name) = LOWER(?)
        ORDER BY yr
        """,
        (metric_name,),
    )
    return [int(r[0]) for r in rows]


def get_metric_amount(metric_name: str, year: int) -> float:
    """Return the amount (in billions) for the given metric and year.
    Raises a ValueError if the pair does not exist.
    """
    rows = _run_query(
        """
        SELECT amount_bil FROM cash_flow_metrics
        WHERE LOWER(metric_name) = LOWER(?) AND yr = ?
        """,
        (metric_name, year),
    )
    if not rows:
        raise ValueError(f"No amount found for metric '{metric_name}' in year {year}")
    return float(rows[0][0])

######################################################################
# Extra (distractor) tools – these are perfectly valid but *not* needed
# for the optimal solution. They exist to make the environment richer.
######################################################################

def describe_metric(metric_name: str) -> str:
    """Return a canned textual description for a metric. Only a few metrics have
    meaningful descriptions; for others a generic string is returned. This tool
    is *not* necessary to solve the target question but may distract a naïve
    agent.
    """
    descriptions = {
        "proceeds from new securitizations": (
            "Cash proceeds generated from newly issued securitizations during a given year."
        ),
        "cash flows received on retained interests and other net cash flows": (
            "Net cash inflows the firm retains after securitization transactions."
        ),
    }
    return descriptions.get(metric_name.lower(), "No detailed description available for this metric.")
