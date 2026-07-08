import sqlite3
from typing import Optional

# Path to the SQLite database that synthetic_db_generator.py creates.
DEFAULT_DB_PATH = "synthetic_finance.db"

############################
# Helper – internal use only
############################

def _fetch_metric(metric: str, db_path: str = DEFAULT_DB_PATH) -> Optional[float]:
    """Return the amount (in millions USD) for the requested metric.

    Parameters
    ----------
    metric : str
        Name of the metric row in the performance_share_july2011 table.
    db_path : str, optional
        Path to the SQLite database.  Defaults to the location that
        synthetic_db_generator.py writes to (synthetic_finance.db).

    Returns
    -------
    float | None
        The numeric value stored for the metric, or ``None`` if the metric is
        not present.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_million FROM performance_share_july2011 WHERE metric = ?",
        (metric,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])

#########################################
# Public tools that the agent can invoke
#########################################

def get_total_fair_value_millions(db_path: str = DEFAULT_DB_PATH) -> float:
    """Return the total fair value (in millions USD) of the July-1-2011
    performance share units grant.
    """
    value = _fetch_metric("fair_value_total", db_path)
    if value is None:
        raise ValueError("Total fair value metric is missing from the database.")
    return value


def get_post_merger_related_millions(db_path: str = DEFAULT_DB_PATH) -> float:
    """Return the portion of the July-1-2011 grant value (in millions USD)
    that relates to post-merger services.
    """
    value = _fetch_metric("post_merger_related", db_path)
    if value is None:
        raise ValueError("Post-merger related metric is missing from the database.")
    return value


def compute_non_post_merger_millions(
    total_millions: float, post_merger_millions: float
) -> float:
    """Given the total fair value and the amount attributable to
    post-merger services, return the remaining value that does NOT relate
    to post-merger services (in millions USD).
    """
    if total_millions < post_merger_millions:
        raise ValueError("Post-merger amount cannot exceed total amount.")
    return total_millions - post_merger_millions


def compute_percentage(
    numerator_millions: float, denominator_millions: float
) -> float:
    """Compute *numerator / denominator* expressed as a percentage (0-100).

    Both inputs are expected to be in the same units (millions USD here).
    """
    if denominator_millions == 0:
        raise ValueError("Denominator cannot be zero when computing percentage.")
    return (numerator_millions / denominator_millions) * 100.0