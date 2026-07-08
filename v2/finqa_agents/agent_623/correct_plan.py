"""correct_plan.py
------------------------------------------------------------------------
This script demonstrates how an *agent* could chain together the public
APIs exposed in `tools.py` to answer the question:

    "What was the average total property & casualty investment earnings
     net realized capital gains from 2002 to 2004?"

It purposefully refrains from accessing the SQLite database directly;
all data travel through the sanctioned tool layer only.
------------------------------------------------------------------------
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

# Import the high-level tools exactly as an agent would do --------------
from tools import (
    list_available_metrics,
    get_metric_value,
    calculate_average,
)


def compute_answer() -> float:
    """Follow the same reasoning steps an agent should take."""
    # 1. Inspect what metrics exist (an agent would usually start here).
    metrics = list_available_metrics()

    # 2. Identify the metric related to *net realized capital gains*.
    #    There is only one such metric in the base database, so we look
    #    for the one that contains that phrase.
    target_metric = None
    for m in metrics:
        if "net_realized_capital_gains" in m:
            target_metric = m
            break
    if target_metric is None:
        raise RuntimeError("Required metric not found in database.")

    # 3. Pull the yearly figures for 2002, 2003 and 2004 via the helper.
    years = [2002, 2003, 2004]
    values = [get_metric_value(target_metric, yr) for yr in years]

    # 4. Compute the arithmetic mean using the dedicated averaging tool.
    average = calculate_average(values)  # type: ignore[arg-type]
    return average


def main() -> None:
    parser = argparse.ArgumentParser(description="Correct plan using tools layer only.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    answer = compute_answer()
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
