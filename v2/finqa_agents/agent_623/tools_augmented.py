"""tools_augmented.py
---------------------------------------------------------------------
A richer toolbox that sits on top of the *augmented* SQLite database
created by `synthetic_db_generator_augmented.py`.

The schema is no longer a single flat table – we now have three tables
(metrics, periods, yearly_values).  These helpers intentionally expose
only *business* concepts so that an LLM agent must chain several tool
calls to reach the final answer.

The correct path to our target answer should, for example, look like:
    1. search_metrics("net realized capital gains")  -> candidate name
    2. get_metric_periods(<name>)                     -> ensure "FY"
    3. get_values(<name>, "FY", [2002, 2003, 2004])  -> list numbers
    4. calculate_average(<that list>)                -> final answer

Many additional helpers — and a few decoy convenience tools — are
included to enlarge the search space and make the environment harder.
---------------------------------------------------------------------
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from statistics import mean
from typing import List, Dict, Sequence

# ------------------------------------------------------------------
# Internal helpers (NOT exposed as public tools) --------------------
# ------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the finance DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ------------------------------------------------------------------
# Public tool functions --------------------------------------------
# ------------------------------------------------------------------

def list_all_metrics() -> List[str]:
    """Return **all** available metric names stored in the database."""
    with _get_connection() as con:
        cur = con.execute("SELECT name FROM metrics ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def search_metrics(keyword: str) -> List[str]:
    """Case-insensitive search over metric names.

    Parameters
    ----------
    keyword : str
        Substring to look for inside metric names.  Returns a list of
        matching names (could be empty).
    """
    pattern = f"%{keyword.lower()}%"
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT name
              FROM metrics
             WHERE LOWER(name) LIKE ?
             ORDER BY name
            """,
            (pattern,),
        )
        return [row[0] for row in cur.fetchall()]


def get_metric_unit(metric_name: str) -> str:
    """Return the unit (e.g. "%", "USD million") used for a metric."""
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT DISTINCT unit
              FROM yearly_values  yv
              JOIN metrics m ON m.id = yv.metric_id
             WHERE m.name = ?
            """,
            (metric_name,),
        )
        rows = [r[0] for r in cur.fetchall()]
        if not rows:
            raise ValueError(f"Metric '{metric_name}' not found.")
        # In our generator every metric should have exactly one unit. If
        # not, we surface all of them so the agent sees the ambiguity.
        return ", ".join(sorted(set(rows)))


def get_metric_periods(metric_name: str) -> List[str]:
    """Return the list of period codes (FY, Q1, …) available for a metric."""
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT DISTINCT period_code
              FROM yearly_values yv
              JOIN metrics m ON m.id = yv.metric_id
             WHERE m.name = ?
             ORDER BY period_code
            """,
            (metric_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_values(metric_name: str, period_code: str, years_json: str | Sequence[int]) -> str:
    """Fetch numeric values for *specific* years and return them as JSON.

    The list of years can be provided as either:
        • a JSON-encoded list  – e.g. "[2002, 2003, 2004]"
        • a regular Python sequence – e.g. [2002, 2003, 2004]

    The returned JSON preserves the order of the requested years, making
    downstream processing predictable.
    """
    years: List[int]
    if isinstance(years_json, str):
        years = json.loads(years_json)
    else:
        years = list(years_json)

    placeholders = ",".join("?" * len(years))
    params = [metric_name, period_code, *years]
    query = f"""
        SELECT yv.year, yv.value
          FROM yearly_values yv
          JOIN metrics m ON m.id = yv.metric_id
         WHERE m.name = ?
           AND yv.period_code = ?
           AND yv.year IN ({placeholders})
    """
    with _get_connection() as con:
        cur = con.execute(query, params)
        data = {year: val for year, val in cur.fetchall()}

    # Preserve order and raise if any missing -------------------------------------------------
    missing = [yr for yr in years if yr not in data]
    if missing:
        raise ValueError(f"No data for {metric_name} / {period_code} in years: {missing}")

    ordered_vals = [float(data[yr]) for yr in years]
    return json.dumps(ordered_vals)


def calculate_average(numbers_json_or_seq: str | Sequence[float]) -> float:
    """Return the arithmetic average of a list of numbers (rounded, 1 d.p.).

    Accepts either a JSON string or a Python list/tuple.
    """
    if isinstance(numbers_json_or_seq, str):
        nums: List[float] = json.loads(numbers_json_or_seq)
    else:
        nums = list(numbers_json_or_seq)

    if not nums:
        raise ValueError("No numbers supplied to calculate_average().")

    return round(mean(nums), 1)

# ------------------------------------------------------------------
# *Decoy* helper – not required for the correct path ----------------
# ------------------------------------------------------------------

def get_quarterly_average(metric_name: str, year: int) -> float:
    """Return the average of Q1–Q4 values for a metric in a given year.

    This function is a *red herring* for the agent because the final
    answer we care about is based on "FY" values, not quarterly ones.
    """
    quarters = ["Q1", "Q2", "Q3", "Q4"]
    vals_json = get_values(metric_name, "Q1", [year])  # to force possible error early
    # Reuse get_values for each quarter to encourage tool-chaining.
    all_quarters = []
    for q in quarters:
        v_json = get_values(metric_name, q, [year])
        all_quarters.extend(json.loads(v_json))
    return round(mean(all_quarters), 2)

# ------------------------------------------------------------------
# Mapping expected by smol-agents -----------------------------------
# ------------------------------------------------------------------

TOOLS: Dict[str, callable] = {
    "list_all_metrics": list_all_metrics,
    "search_metrics": search_metrics,
    "get_metric_unit": get_metric_unit,
    "get_metric_periods": get_metric_periods,
    "get_values": get_values,
    "calculate_average": calculate_average,
    # Decoys
    "get_quarterly_average": get_quarterly_average,
}
