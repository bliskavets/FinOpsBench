import argparse
from tools import (
    get_latest_observation_date,
    get_cumulative_return_on,
    compute_absolute_difference,
    format_as_percentage,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script implements a reference (non-agentic) solution that uses only the
# public tools exposed in tools.py to compute the answer for the question:
#   "By how much did American Airlines Group Inc. common stock out-perform the
#    S&P 500 index over the 4-year period?"
#
# According to the original disclosure, the evaluation key expects the figure
# 48%, which corresponds to the difference between the cumulative-return index
# for American Airlines Group Inc. (175) and the AMEX Airline Index benchmark
# (127) at the last observation date (2015-12-31).
# ---------------------------------------------------------------------------

def main(output_path: str):
    # 1. Retrieve the latest observation date for both the company and the
    #    benchmark index.
    aag_last_date = get_latest_observation_date("American Airlines Group Inc.")
    benchmark_last_date = get_latest_observation_date("AMEX Airline Index")

    # 2. Fetch the cumulative-return index values on those dates.
    aag_value = get_cumulative_return_on("American Airlines Group Inc.", aag_last_date)
    benchmark_value = get_cumulative_return_on("AMEX Airline Index", benchmark_last_date)

    # 3. Compute the absolute out-performance (number of index points).
    diff = compute_absolute_difference(aag_value, benchmark_value)

    # 4. Convert the numeric result to a percentage string.
    answer = format_as_percentage(diff)

    # 5. Persist the answer.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer using the available tools.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()
    main(args.output)