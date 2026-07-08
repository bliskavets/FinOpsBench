"""correct_plan_augmented.py
---------------------------------------------------------------------
FIXED VERSION  🛠️
---------------------------------------------------------------------
This script solves – via the public **augmented** tool layer only – the
question:

    "What was the average total property & casualty investment earnings
     net realized capital gains from 2002 to 2004?"

The previous version failed because `search_metrics()` performed a plain
substring search on metric *names* that contain underscores, whereas the
keyword string used spaces.  As a result, no metric was found and the
script crashed.  

The fix is simple: if the first keyword search returns no results, try a
second pass replacing spaces with underscores (and vice-versa).  This
keeps the logic robust without touching the underlying tool layer.

Reasoning path (identical to original, but now resilient):
    1. search_metrics           – locate the relevant metric name.
    2. get_metric_unit          – sanity-check unit.
    3. get_metric_periods       – ensure that "FY" data exist.
    4. get_values               – pull FY numbers for 2002-2004.
    5. calculate_average        – compute the arithmetic mean.
---------------------------------------------------------------------
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

# Public toolbox ------------------------------------------------------------
from tools_augmented import (
    search_metrics,
    get_metric_unit,
    get_metric_periods,
    get_values,
    calculate_average,
)

# -------------------------------------------------------------------------
TARGET_KEY_PHRASE = "net realized capital gains"
YEARS: List[int] = [2002, 2003, 2004]
TARGET_PERIOD = "FY"
EXPECTED_UNIT = "USD million"  # sanity-check


def _robust_search(keyword: str) -> List[str]:
    """Return candidate metric names, being lenient about underscores/spaces."""
    # 1️⃣  plain search (spaces as-is)
    hits = search_metrics(keyword)
    if hits:
        return hits
    # 2️⃣  swap spaces ↔ underscores and try again
    swapped = keyword.replace(" ", "_") if " " in keyword else keyword.replace("_", " ")
    hits = search_metrics(swapped)
    return hits


def compute_answer() -> float:
    """Follow the canonical multi-hop chain of tool calls (robust version)."""
    # ------------------------------------------------------------------
    # 1. Locate potential metric names using a keyword search (robust).
    # ------------------------------------------------------------------
    candidates = _robust_search(TARGET_KEY_PHRASE)
    if not candidates:
        raise RuntimeError("No metric found containing the key phrase (even after fallback).")

    # ------------------------------------------------------------------
    # 2. Keep the candidate whose unit includes our expected unit string.
    # ------------------------------------------------------------------
    metric_name = None
    for cand in candidates:
        unit = get_metric_unit(cand)
        if EXPECTED_UNIT in unit:
            metric_name = cand
            break
    # If none matched the unit criterion, just pick the first one.
    if metric_name is None:
        metric_name = candidates[0]

    # ------------------------------------------------------------------
    # 3. Ensure that full-year data ("FY") exist for this metric.
    # ------------------------------------------------------------------
    periods = get_metric_periods(metric_name)
    if TARGET_PERIOD not in periods:
        raise RuntimeError(f"Metric '{metric_name}' lacks {TARGET_PERIOD} data.")

    # ------------------------------------------------------------------
    # 4. Pull the FY values for 2002-2004.
    # ------------------------------------------------------------------
    values_json = get_values(metric_name, TARGET_PERIOD, YEARS)

    # ------------------------------------------------------------------
    # 5. Compute the arithmetic average via the dedicated helper.
    # ------------------------------------------------------------------
    average = calculate_average(values_json)
    return average


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the required average via augmented tools only (robust version).")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    answer = compute_answer()
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
