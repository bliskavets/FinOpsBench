import argparse

from tools import (
    get_metric_value,
    calculate_difference,
    format_as_signed_one_decimal,
)

# -----------------------------------------------------------------------------
# Correct plan (minimal environment)
# -----------------------------------------------------------------------------
# Question to solve:
#   "What is the change in percentage points in debt-to-capital ratio from 2008
#    to 2009?"
#
# High-level reasoning steps implemented below:
#   1. Fetch the debt-to-capital value for 2008 from the database via
#      `get_metric_value`.
#   2. Fetch the corresponding value for 2009.
#   3. Compute the difference (Δ = 2009 − 2008) using `calculate_difference`.
#   4. Format the result as a signed number with one decimal place via
#      `format_as_signed_one_decimal`.
# -----------------------------------------------------------------------------

METRIC_NAME = "debt_to_capital"
YEAR_FROM = 2008
YEAR_TO = 2009


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1 & 2: retrieve raw metric values.
    value_2008 = get_metric_value(METRIC_NAME, YEAR_FROM)
    value_2009 = get_metric_value(METRIC_NAME, YEAR_TO)

    # Step 3: compute the change in percentage points.
    delta = calculate_difference(value_2008, value_2009)

    # Step 4: pretty-print.
    answer = format_as_signed_one_decimal(delta)

    # Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()