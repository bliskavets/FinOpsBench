"""correct_plan.py
--------------------------------
Implements the _reference_ solution to the task **using only the public
tools defined in tools.py**.  The file is intentionally simple but it
illustrates the multi-hop reasoning path an autonomous agent must follow:

1. Identify which two consecutive years we care about (2015 ➜ 2016).
2. Fetch the metric values for those two years via the database-backed
   abstraction `get_metric_value`.
3. Run a percentage-change computation with the helper
   `calculate_percentage_change`.
4. Persist the final answer (a string like "13.5%") to the requested
   output path.
"""
from __future__ import annotations

import argparse

# Import ONLY the public surface of the tools module
from tools import (
    list_years_for_metric,
    get_metric_value,
    calculate_percentage_change,
)


METRIC_NAME = "interest net of capitalized interest"


def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description="Compute the percentage increase in 'interest net of capitalized interest' between 2015 and 2016 using provided tools.")
    parser.add_argument("--output", required=True, help="File path to write the computed answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Discover available years for the metric so we do not rely
    # on hard-coding the year list (an agent would have to do the same).
    # ------------------------------------------------------------------
    years_available = list_years_for_metric(METRIC_NAME)
    if 2015 not in years_available or 2016 not in years_available:
        raise ValueError("Database does not contain required years 2015 and 2016 for metric computation.")

    # ------------------------------------------------------------------
    # STEP 2 – Retrieve the numeric values for the two target years.
    # ------------------------------------------------------------------
    value_2015 = get_metric_value(2015, METRIC_NAME)
    value_2016 = get_metric_value(2016, METRIC_NAME)

    # ------------------------------------------------------------------
    # STEP 3 – Calculate percentage change (increase) via helper.
    # ------------------------------------------------------------------
    answer = calculate_percentage_change(value_2015, value_2016)  # returns formatted string like "13.5%"

    # ------------------------------------------------------------------
    # STEP 4 – Persist result.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fout:
        fout.write(answer)


if __name__ == "__main__":
    main()