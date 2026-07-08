import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import Tuple

"""tools_augmented.py
----------------------------------------------------
A richer, more fine-grained toolset that sits on top of the
augmented synthetic database produced by
`synthetic_db_generator_augmented.py`.

The design goal is to require an agent to chain multiple tools in order
to retrieve the numeric facts and transform them into the final answer.
While only a subset of the functions are **necessary** for the benchmark
question, additional decoy helpers are provided to increase the action
space and make tool selection less trivial.
"""

DB_PATH = "synthetic_finance.db"  # default path used across the project

# ---------------------------------------------------------------------------
# Core helper: low-level DB access (kept private)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()):
    """Execute a read-only SQL query and return all rows as a list."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public Tool 1: discover the internal identifier for a metric
# ---------------------------------------------------------------------------

def get_metric_id_by_name(metric_name: str) -> int:
    """
    Resolve the *metric_id* corresponding to a human-readable metric name.

    Parameters
    ----------
    metric_name : str
        Exact string stored in `financial_metrics.metric_name`.

    Returns
    -------
    int
        Internal identifier used as a foreign key inside the DB.
    """
    rows = _run_query(
        "SELECT metric_id FROM financial_metrics WHERE metric_name = ?;",
        (metric_name,),
    )
    if not rows:
        raise ValueError(f"Metric '{metric_name}' not found in database")
    return rows[0][0]

# ---------------------------------------------------------------------------
# Public Tool 2: discover the internal identifier for a calendar year
# ---------------------------------------------------------------------------

def get_year_id(calendar_year: int) -> int:
    """
    Given a calendar year (e.g. 2016) return its surrogate *year_id*.
    """
    rows = _run_query(
        "SELECT year_id FROM years WHERE calendar_year = ?;",
        (calendar_year,),
    )
    if not rows:
        raise ValueError(f"Calendar year {calendar_year} not present in DB")
    return rows[0][0]

# ---------------------------------------------------------------------------
# Public Tool 3: fetch the raw amount & unit for a (year, metric) pair
# ---------------------------------------------------------------------------

def get_financial_value_with_unit(calendar_year: int, metric_name: str) -> Tuple[float, str]:
    """
    Retrieve the *amount* and *unit* stored for the specified metric in the
    given year.  No unit conversion is performed at this stage.

    Returns
    -------
    (amount: float, unit: str)
        Example: (74600.0, 'kUSD')
    """
    metric_id = get_metric_id_by_name(metric_name)
    year_id = get_year_id(calendar_year)

    rows = _run_query(
        """
        SELECT amount, unit
          FROM yearly_financial_values
         WHERE year_id  = ?
           AND metric_id = ?;
        """,
        (year_id, metric_id),
    )
    if not rows:
        raise ValueError(
            f"No financial value for metric '{metric_name}' in year {calendar_year}"
        )
    return float(rows[0][0]), rows[0][1]

# ---------------------------------------------------------------------------
# Public Tool 4: convert arbitrary stored units into millions of USD
# ---------------------------------------------------------------------------

def convert_to_millions(amount: float, unit: str) -> float:
    """
    Convert the *amount* recorded with the given *unit* into millions of USD.
    """
    rows = _run_query(
        "SELECT multiplier_to_millions FROM unit_conversions WHERE unit = ?;",
        (unit,),
    )
    if not rows:
        raise ValueError(f"No conversion factor registered for unit '{unit}'")
    multiplier = float(rows[0][0])
    return amount * multiplier

# ---------------------------------------------------------------------------
# Public Tool 5: high-level helper that wraps tools 3 & 4
# ---------------------------------------------------------------------------

def get_metric_value_in_millions(calendar_year: int, metric_name: str) -> float:
    """
    One-stop shop to obtain the metric value in *millions* of USD.
    Internally calls `get_financial_value_with_unit` + `convert_to_millions`.
    """
    amount, unit = get_financial_value_with_unit(calendar_year, metric_name)
    return convert_to_millions(amount, unit)

# ---------------------------------------------------------------------------
# Public Tool 6: generic percentage-change calculator
# ---------------------------------------------------------------------------

def compute_percentage_change(previous: float, current: float, precision: int = 1) -> str:
    """
    Compute and pretty-print the percentage change from *previous* to *current*.
    Rounds using *half-up* semantics.
    """
    if previous == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of 0")
    change_pct = (current - previous) / previous * 100.0
    rounded = Decimal(change_pct).quantize(
        Decimal("1." + ("0" * precision)), rounding=ROUND_HALF_UP
    )
    return f"{rounded}%"

# ---------------------------------------------------------------------------
# Decoy Tool 7: list all available metrics (not required for the answer)
# ---------------------------------------------------------------------------

def list_available_metrics() -> list:
    """Return a list of every metric name stored in the DB."""
    rows = _run_query("SELECT metric_name FROM financial_metrics;")
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Decoy Tool 8: fetch a random value for a year (irrelevant to the task)
# ---------------------------------------------------------------------------

def get_random_financial_value(calendar_year: int) -> Tuple[str, float, str]:
    """
    For distraction: pick a random metric for the given year and return its
    (metric_name, amount, unit).
    """
    import random

    year_id = get_year_id(calendar_year)
    rows = _run_query(
        """
        SELECT m.metric_name, v.amount, v.unit
          FROM yearly_financial_values v
          JOIN financial_metrics m USING(metric_id)
         WHERE v.year_id = ?;
        """,
        (year_id,),
    )
    if not rows:
        raise ValueError("Year has no stored financial values")
    return random.choice(rows)
