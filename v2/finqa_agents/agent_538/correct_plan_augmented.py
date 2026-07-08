import argparse

from tools_augmented import (
    get_company_id,
    get_metric_value,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Constants for the concrete question we need to answer
# ---------------------------------------------------------------------------
COMPANY_TICKER = "HUM"  # Humana Inc.
METRIC_NAME = "TOTAL_RETURN"  # The metric relevant to the stock-price graph
DATE_2011 = "12/31/2011"
DATE_2012 = "12/31/2012"


def main():
    """Follow a multi-hop plan (mirroring what an agent should do) to compute
    the percent decline in HUM TOTAL_RETURN from 2011 to 2012 using the
    *augmented* tool layer.

    Steps:
      1. Resolve HUM ticker to its internal company_id.
      2. Retrieve TOTAL_RETURN values for the two relevant dates.
      3. Compute the percentage change.
      4. Round to nearest whole percent and format with a trailing % sign.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1 – translate ticker to internal id (extra hop vs. non-augmented env)
    company_id = get_company_id(COMPANY_TICKER)

    # Step 2 – pull the metric values for each year
    value_2011 = get_metric_value(company_id, METRIC_NAME, DATE_2011)
    value_2012 = get_metric_value(company_id, METRIC_NAME, DATE_2012)

    # Step 3 – compute decline (negative number expected)
    percent_change = calculate_percentage_change(value_2011, value_2012)

    # Step 4 – round & format
    answer = f"{round(percent_change)}%"  # e.g. -21%

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
