import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _fetch_metric(metric: str) -> Optional[float]:
    """Internal helper that queries the pool_financials table for a given metric.

    Parameters
    ----------
    metric : str
        Name of the metric as stored in the `metric` column.

    Returns
    -------
    Optional[float]
        The numeric amount (in billions) if the metric exists, otherwise ``None``.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_billion FROM pool_financials WHERE metric = ? LIMIT 1;",
        (metric,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# Public tools that an agent can invoke.
# ---------------------------------------------------------------------------

def get_allowance_for_prime_mortgage_option_arm() -> float:
    """Return the allowance for loan losses (in billions) that was recorded for the
    prime mortgage and option ARM pools of loans.

    This value corresponds to the specific metric
    ``allowance_for_loan_losses_prime_mortgage_and_option_arm`` stored in the
    synthetic finance database.
    """
    value = _fetch_metric("allowance_for_loan_losses_prime_mortgage_and_option_arm")
    if value is None:
        raise ValueError("Allowance metric not found in the database.")
    return value


def get_net_aggregate_carrying_amount_of_pools() -> float:
    """Return the net aggregate carrying amount of the pools (in billions) that have
    an allowance for loan losses recorded.

    This value corresponds to the specific metric ``net_aggregate_carrying_amount_pools``
    stored in the synthetic finance database.
    """
    value = _fetch_metric("net_aggregate_carrying_amount_pools")
    if value is None:
        raise ValueError("Carrying amount metric not found in the database.")
    return value
