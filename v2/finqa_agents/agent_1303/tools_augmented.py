import os
import sqlite3
import random
from typing import List, Dict, Union

"""
A richer toolset that operates on the **augmented** synthetic finance database produced
by `synthetic_db_generator_augmented.py`.

The design purposefully separates the retrieval of identifiers from the retrieval of
numeric values so that an agent needs to perform several hops (look-ups → ids → values)
before it is able to compute the required percentage.

Besides the essential tools, a handful of secondary / potentially distracting tools
are exposed.  They return truthful but ultimately irrelevant data for the main task.
"""

###############################################################################
# DB helpers (NOT exposed)                                                    #
###############################################################################

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _require_db():
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. Did you run the generator?"
        )


def _connect():
    _require_db()
    return sqlite3.connect(_DB_PATH)

###############################################################################
# Tools exposed to the agent                                                  #
###############################################################################

def list_business_units() -> List[str]:
    """Return the list of all business unit names present in the DB."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM business_units ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def fetch_business_unit_id(business_unit_name: str) -> int:
    """Return the internal identifier for a given business-unit name."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM business_units WHERE name = ?;", (business_unit_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown business unit: '{business_unit_name}'.")
        return int(row[0])


def list_metric_names() -> List[str]:
    """Return the list of metric names registered in the DB."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def fetch_metric_id(metric_name: str) -> int:
    """Return the internal identifier for a given metric name."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown metric name: '{metric_name}'.")
        return int(row[0])


def fetch_metric_value_by_ids(business_unit_id: int, year: int, metric_id: int) -> float:
    """Return a numeric metric value given *IDs* for business-unit & metric.

    Parameters
    ----------
    business_unit_id : int
        Row id of `business_units` table.
    year : int
        Fiscal year (e.g., 2009).
    metric_id : int
        Row id of `metrics` table.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
              FROM business_unit_metrics
             WHERE business_unit_id = ?
               AND year = ?
               AND metric_id = ?;
            """,
            (business_unit_id, year, metric_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value for business_unit_id={business_unit_id}, year={year}, metric_id={metric_id}."
            )
        return float(row[0])

###############################################################################
# Helper tools for computations                                              #
###############################################################################

def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> str:
    """Return `numerator / denominator` as a whole-number percentage string (e.g. "97%")."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage.")
    pct = round((float(numerator) / float(denominator)) * 100)
    return f"{pct}%"

###############################################################################
# Secondary / distractor tools                                               #
###############################################################################

def get_random_metric_value(year: int) -> float:
    """Return a random metric value for a random business unit and metric (distractor)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM business_unit_metrics WHERE year = ? ORDER BY RANDOM() LIMIT 1;",
            (year,),
        )
        return float(cur.fetchone()[0])


def get_average_metric_across_units(metric_name: str, year: int) -> float:
    """Return the average value of a metric across all business units for a given year.
    Primarily included as a decoy tool – **not** needed for the main question.
    """
    metric_id = fetch_metric_id(metric_name)
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(value)
              FROM business_unit_metrics
             WHERE metric_id = ? AND year = ?;
            """,
            (metric_id, year),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(f"No data for metric '{metric_name}' in year {year}.")
        return float(row[0])
