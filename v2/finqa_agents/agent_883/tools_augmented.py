"""tools_augmented.py

A richer set of abstractions built on top of the augmented synthetic_finance.db.
The goal is to force an agent to compose several calls in order to obtain the
final answer.  Direct helpers that would solve the task in a single call are
intentionally **not** provided.

Each helper connects to the SQLite DB lazily so that the module keeps a very
small memory footprint when imported by the agent runtime.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Global DB location (over-rideable for testing)
# ---------------------------------------------------------------------------

DB_PATH: str = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: Tuple | List = ()) -> List[sqlite3.Row]:
    """Run a SELECT and return the rows as a list of sqlite3.Row objects."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Tool 1: list_metrics_by_category
# ---------------------------------------------------------------------------

def list_metrics_by_category(category: str) -> List[str]:
    """
    Return *names* of all metrics that belong to a given high-level category –
    e.g. "liquidity", "balance_sheet".

    Useful for discovery when the agent only knows the thematic bucket but not
    the exact metric identifier.
    """
    rows = _fetch_all(
        "SELECT metric_name FROM metrics WHERE category = ? ORDER BY metric_name;",
        (category,),
    )
    return [r["metric_name"] for r in rows]

# ---------------------------------------------------------------------------
# Tool 2: get_metric_id
# ---------------------------------------------------------------------------

def get_metric_id(metric_name: str) -> int:
    """
    Translate a *human readable* metric name into the internal integer
    `metric_id` used in the database.
    """
    rows = _fetch_all("SELECT metric_id FROM metrics WHERE metric_name = ?;", (metric_name,))
    if not rows:
        raise ValueError(f"Metric '{metric_name}' not found in metrics table.")
    return int(rows[0]["metric_id"])

# ---------------------------------------------------------------------------
# Tool 3: list_final_reports_for_year
# ---------------------------------------------------------------------------

def list_final_reports_for_year(fiscal_year: int) -> List[int]:
    """
    Return a list of report_id values for the *final* (audited) reports that
    correspond to the supplied fiscal year.

    Although for this synthetic set-up there is exactly one such row, the
    function intentionally returns a *list* so that the agent needs to select
    the correct element or iterate.
    """
    rows = _fetch_all(
        """
        SELECT report_id
          FROM yearly_reports
         WHERE fiscal_year = ?
           AND is_final    = 1
        ORDER BY version; -- deterministic ordering
        """,
        (fiscal_year,),
    )
    return [int(r["report_id"]) for r in rows]

# ---------------------------------------------------------------------------
# Tool 4: get_metric_value
# ---------------------------------------------------------------------------

def get_metric_value(report_id: int, metric_id: int) -> float:
    """
    Retrieve the *amount_mil* (in millions of USD) for a given `(report_id,
    metric_id)` pair.
    """
    rows = _fetch_all(
        """
        SELECT amount_mil
          FROM metric_values
         WHERE report_id = ?
           AND metric_id = ?
        LIMIT 1;
        """,
        (report_id, metric_id),
    )
    if not rows:
        raise ValueError(
            f"No metric_values entry found for report_id={report_id}, metric_id={metric_id}."
        )
    return float(rows[0]["amount_mil"])

# ---------------------------------------------------------------------------
# Tool 5: compute_percentage_change
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float, decimals: int = 1) -> str:
    """
    Utility to convert two raw numeric amounts into a human-readable percentage
    change string rounded to *decimals* decimal places (default 1).

    Example: compute_percentage_change(90, 100) → "-10.0%".
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change with zero baseline.")
    pct = (new_value - old_value) / old_value * 100.0
    pct_rounded = round(pct, decimals)
    # Avoid the -0.0 quirk
    if pct_rounded == -0.0:
        pct_rounded = 0.0
    return f"{pct_rounded}%"

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (to add complexity)
# ---------------------------------------------------------------------------

def list_preliminary_reports_for_year(fiscal_year: int) -> List[int]:
    """
    Return report IDs for *preliminary* versions of the statements.  These are
    *not* to be used for the final answer but are exposed deliberately to trip
    up simplistic strategies.
    """
    rows = _fetch_all(
        "SELECT report_id FROM yearly_reports WHERE fiscal_year = ? AND is_final = 0;",
        (fiscal_year,),
    )
    return [int(r["report_id"]) for r in rows]
