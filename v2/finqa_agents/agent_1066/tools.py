import sqlite3
from functools import lru_cache

"""
A small collection of domain-specific helper functions ("tools") that an
agent can call.  They purposefully expose only *abstract* operations that
are relevant to the current task (cigarette shipment volumes) instead of
raw SQL.  This forces the user/agent to reason in several steps rather
than fetching the final answer with a single query.

The functions are written in a stateless, deterministic style so they can
safely be used by external LLM agents through the smol-agents interface.
"""

DB_PATH = "synthetic_finance.db"  # Relative path used by the tests / runner

###############################################################################
# Low-level data access helpers (kept private – not meant to be used directly)
###############################################################################

def _run_scalar(query: str, params: tuple):
    """Executes *one* SELECT that is expected to return exactly one row / one
    column.  Returns that single value (already Python-typed).
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for the given parameters")
        return row[0]

###############################################################################
# Public tool functions (these are exposed to the agent)
###############################################################################

@lru_cache(maxsize=None)
def get_shipment_volume_billion(product: str, year: int) -> float:
    """Return the shipment volume (in billions of units) for a *specific*
    tobacco product and calendar year.

    Example usage:  get_shipment_volume_billion("cigarettes", 2016)
    """
    query = """SELECT volume_billion FROM shipments
               WHERE product = ? AND year = ?"""
    return float(_run_scalar(query, (product, year)))


@lru_cache(maxsize=None)
def get_percent_change_vs_prior_year(product: str, year: int) -> float:
    """Return the recorded percentage change (vs. the preceding year) for a
    given product and year.  Values are stored in the database using the
    usual sign convention – *negative* for a decrease, positive for an
    increase.
    """
    query = """SELECT pct_change FROM percent_changes
               WHERE product = ? AND year = ?"""
    return float(_run_scalar(query, (product, year)))


def get_baseline_total_volume() -> float:
    """Return the baseline *total* volume that corresponds to the 100 % row
    in the percentages table contained in the 10-K narrative.  For this
    synthetic environment the baseline is fixed at 100 billion units.
    """
    return 100.0


def apply_percent_change_to_excess(excess: float, percent_change: float, reference_volume: float) -> float:
    """Apply the *same* percent change that affected the reference volume to
    an *excess* amount above the baseline.  This helper encapsulates the
    non-obvious formula used in the official solution so that an agent can
    call it directly once it has obtained the necessary inputs via other
    tools.

    Mathematically:
        result = excess - (percent_change / 100) * reference_volume

    The rationale comes from the wording of the question which asks what
    the *excess* above the 100-billion baseline would be if the same
    decline occurred again.
    """
    return excess - (percent_change / 100.0) * reference_volume