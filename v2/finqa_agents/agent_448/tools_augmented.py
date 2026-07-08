import sqlite3
from typing import List, Tuple, Optional

# Path to the augmented SQLite DB that synthetic_db_generator_augmented.py will create
DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper – low-level DB access (hidden from agent, only used inside this module)
# -----------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Utility wrapper that executes a SELECT returning a single row (or None)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()

# -----------------------------------------------------------------------------
# Dimension-level access tools (encourage multi-hop reasoning)
# -----------------------------------------------------------------------------

def get_year_dim_id(fiscal_year: int) -> int:
    """
   Return the surrogate key (year_id) for a given fiscal year from dim_year.

    Example
    -------
    >>> get_year_dim_id(2009)
    3
    """
    row = _fetch_one(
        "SELECT year_id FROM dim_year WHERE fiscal_year = ?;",
        (fiscal_year,),
    )
    if row is None:
        raise ValueError(f"Fiscal year {fiscal_year} not found in dimension table.")
    return int(row[0])

def get_metric_dim_id(metric_name: str) -> int:
    """
    Return the surrogate key (metric_id) for the provided canonical metric_name.

    metric_name must exactly match dim_metric.metric_name (case-sensitive).
    """
    row = _fetch_one(
        "SELECT metric_id FROM dim_metric WHERE metric_name = ?;",
        (metric_name,),
    )
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in dimension table.")
    return int(row[0])

# -----------------------------------------------------------------------------
# Fact-level access tools
# -----------------------------------------------------------------------------

def get_metric_amount(year_id: int, metric_id: int) -> float:
    """
    Retrieve the numeric amount for a (year_id, metric_id) tuple from fact_metric_value.

    The returned number is *exactly* the stored value (units can vary – caller must
    interpret using get_metric_unit if needed).
    """
    row = _fetch_one(
        "SELECT amount FROM fact_metric_value WHERE year_id = ? AND metric_id = ?;",
        (year_id, metric_id),
    )
    if row is None:
        raise ValueError(
            f"No fact value recorded for year_id={year_id} & metric_id={metric_id}."
        )
    return float(row[0])

def get_metric_unit(year_id: int, metric_id: int) -> str:
    """Return the unit string stored alongside the metric value (e.g., 'USD_MILLION')."""
    row = _fetch_one(
        "SELECT unit FROM fact_metric_value WHERE year_id = ? AND metric_id = ?;",
        (year_id, metric_id),
    )
    if row is None:
        raise ValueError(
            f"No unit information for year_id={year_id} & metric_id={metric_id}."
        )
    return str(row[0])

# -----------------------------------------------------------------------------
# Numeric helpers – deliberately split to increase hop count
# -----------------------------------------------------------------------------

def subtract(minuend: float, subtrahend: float) -> float:
    """Return (minuend − subtrahend). Kept as a separate tool to require chaining."""
    return minuend - subtrahend

def divide(numerator: float, denominator: float) -> float:
    """Return safe division result numerator / denominator as float."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    return numerator / denominator

def multiply(value: float, factor: float) -> float:
    """Utility to multiply two numbers (used to convert ratios to percentages)."""
    return value * factor

# -----------------------------------------------------------------------------
# Convenience but *decoy* tools (can mislead an agent)
# -----------------------------------------------------------------------------

def list_all_metric_names() -> List[str]:
    """Return a list of every metric_name present in dim_metric (decoy inclusive)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_name FROM dim_metric ORDER BY metric_name;")
        return [row[0] for row in cur.fetchall()]


def get_goodwill_impairment_amount(fiscal_year: int) -> float:
    """
    Return the goodwill impairment amount for a given fiscal year (decoy info).

    Value is in USD *thousand*.
    """
    row = _fetch_one(
        "SELECT amount_thousand FROM goodwill_impairment WHERE fiscal_year = ? AND asset_type = 'goodwill';",
        (fiscal_year,),
    )
    if row is None:
        raise ValueError(f"No goodwill impairment for year {fiscal_year} in table.")
    return float(row[0])

# -----------------------------------------------------------------------------
# HIGH-LEVEL helper (still split to preserve multi-hop): pulls numeric amount by
# human-readable fiscal year & canonical metric name in one function. Agent might
# choose either granular calls above or this convenience wrapper.
# -----------------------------------------------------------------------------

def fetch_metric_amount_by_year(metric_name: str, fiscal_year: int) -> float:
    """
    Retrieve a metric amount directly by (metric_name, fiscal_year).

    This wraps the 3-step process (year_id lookup → metric_id lookup → fact lookup)
    into a single call. Provided to allow alternative strategies but not strictly
    necessary for the optimal plan.
    """
    year_id = get_year_dim_id(fiscal_year)
    metric_id = get_metric_dim_id(metric_name)
    return get_metric_amount(year_id, metric_id)
