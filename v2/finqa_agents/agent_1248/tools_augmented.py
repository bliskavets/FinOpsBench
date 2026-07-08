"""tools_augmented.py – Extended toolset for the augmented synthetic environment.

The DB schema (see `synthetic_db_generator_augmented.py`) is intentionally
more normalized and noisy than in the vanilla version. These tools expose small
atomic pieces of functionality that—when orchestrated correctly—allow the agent
to recover the sought-after figures and compute the final answer. A handful of
additional / misleading helpers are also exported to increase the breadth of
options available to the agent.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

# -----------------------------------------------------------------------------
# Constants & helpers
# -----------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


class _DB:
    """Context-manager helper for a read-only SQLite connection."""

    def __enter__(self):
        # SQLite supports URI filenames – use immutable=1 to safeguard writes.
        self.conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)
        self.conn.row_factory = sqlite3.Row
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.conn.close()
        return False  # propagate exceptions if any


# -----------------------------------------------------------------------------
# Core navigation helpers (expected to be genuinely useful) --------------------
# -----------------------------------------------------------------------------

def get_reports_for_year(year: int, consolidated_only: bool = False) -> List[Dict[str, Any]]:
    """Return all reports for a given fiscal year.

    Args:
        year: 4-digit integer (e.g. 2012).
        consolidated_only: If True – filter to *consolidated* reports only.

    Returns:
        A list of dictionaries with keys: id, entity, is_consolidated.
    """
    query = "SELECT id, entity, is_consolidated FROM reports WHERE year = ?"
    params = [year]
    if consolidated_only:
        query += " AND is_consolidated = 1"
    with _DB() as conn:
        rows = conn.execute(query + ";", params).fetchall()
    return [dict(r) for r in rows]


def is_report_consolidated(report_id: int) -> bool:
    """Return True if the given report-id corresponds to a consolidated report."""
    with _DB() as conn:
        row = conn.execute("SELECT is_consolidated FROM reports WHERE id = ?;", (report_id,)).fetchone()
    if row is None:
        raise ValueError(f"Report id {report_id} does not exist in DB")
    return bool(row["is_consolidated"])


def list_metric_names() -> List[str]:
    """Return all metric names recorded in the `metrics` dictionary table."""
    with _DB() as conn:
        rows = conn.execute("SELECT name FROM metrics ORDER BY name ASC;").fetchall()
    return [r["name"] for r in rows]


def get_metric_value(report_id: int, metric_name: str) -> float:
    """Fetch a numeric metric for a given report.

    Example usage::

        reports = get_reports_for_year(2012, consolidated_only=True)
        rid = reports[0]['id']
        val = get_metric_value(rid, 'weighted_avg_coupon')

    Raises:
        KeyError/ValueError if metric or data point is missing.
    """
    with _DB() as conn:
        metric_row = conn.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,)).fetchone()
        if metric_row is None:
            raise KeyError(f"Metric '{metric_name}' not found in dictionary table.")
        metric_id = metric_row["id"]
        data_row = conn.execute(
            "SELECT value FROM borrowing_data WHERE report_id = ? AND metric_id = ?;",
            (report_id, metric_id),
        ).fetchone()
        if data_row is None:
            raise ValueError(f"No recorded value for metric '{metric_name}' in report {report_id}.")
        return float(data_row["value"])


def compute_difference(higher_rate: float, lower_rate: float) -> float:
    """Return the positive difference between two rates (rounded to one decimal)."""
    return round(higher_rate - lower_rate, 1)

# -----------------------------------------------------------------------------
# Convenience wrappers – can shorten the hop-count but are *not* mandatory -----
# -----------------------------------------------------------------------------

def get_weighted_average_coupon(report_id: int) -> float:
    """Return `weighted_avg_coupon` for the specified report."""
    return get_metric_value(report_id, "weighted_avg_coupon")


def get_effective_avg_after_swaps(report_id: int) -> float:
    """Return `effective_avg_after_swaps` for the specified report."""
    return get_metric_value(report_id, "effective_avg_after_swaps")

# -----------------------------------------------------------------------------
# Decoy helpers – exposed to potentially mislead simplistic strategies ---------
# -----------------------------------------------------------------------------

def get_average_duration(report_id: int) -> float:
    """Return the (irrelevant) `average_duration` metric – **not** useful for the task."""
    return get_metric_value(report_id, "average_duration")


def get_weighted_avg_coupon_local_currency(report_id: int) -> float:
    """Irrelevant local-currency coupon; may differ from the headline figure."""
    return get_metric_value(report_id, "weighted_avg_coupon_local_currency")


def get_effective_avg_before_swaps(report_id: int) -> float:
    """Borrowing rate before swaps (decoy)."""
    return get_metric_value(report_id, "effective_avg_before_swaps")
