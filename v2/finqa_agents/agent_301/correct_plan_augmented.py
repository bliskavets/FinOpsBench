import argparse
from tools_augmented import (
    resolve_metric_alias,
    list_available_years,
    get_metric_value,
    calculate_percentage_change,
)

# ----------------------------------------------------------------------------
# correct_plan_augmented.py
# ----------------------------------------------------------------------------
# This script demonstrates (for evaluation purposes) one concrete, multi-step
# plan that arrives at the answer to the question:
#     "What was the percentage change in loans reported from 2012 to 2013?"
# The plan intentionally goes through the alias-resolution pathway so that an
# agent can follow a similar reasoning chain when only given the alias that
# appears inside the scenario narrative ("loans 2013 reported").
# ----------------------------------------------------------------------------

def main(output_path: str):
    # Step 1. Resolve the textual alias found in the narrative to the canonical
    #         metric name stored in the database.
    alias = "loans 2013 reported"
    metric_name = resolve_metric_alias(alias)  # -> "loans reported"

    # Step 2. Ensure that the calendar years we care about are actually present.
    years_available = list_available_years()
    if 2012 not in years_available or 2013 not in years_available:
        raise ValueError("Required years 2012 and 2013 are missing from DB")

    # Step 3. Fetch the numeric values (in millions) for each year.
    amount_2012 = get_metric_value(metric_name, 2012)
    amount_2013 = get_metric_value(metric_name, 2013)

    # Step 4. Compute the percentage change, rounding to the nearest whole %.
    pct_change_str = calculate_percentage_change(amount_2012, amount_2013, rounding="nearest")

    # Step 5. Persist the answer so that the evaluation harness can compare.
    with open(output_path, "w") as f:
        f.write(pct_change_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute % change in JPMorgan 'loans reported' (2012→2013) using augmented tools")
    parser.add_argument("--output", required=True, help="File path to write the answer string to")
    args = parser.parse_args()
    main(args.output)
