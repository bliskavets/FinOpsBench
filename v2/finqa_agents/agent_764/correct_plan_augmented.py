import argparse

from tools_augmented import (
    list_available_companies,
    get_company_id,
    list_available_metrics,
    get_metric_id,
    fetch_metric_value,
    compute_difference,
)

"""
correct_plan_augmented.py
-------------------------
This script implements a fully-deterministic solution for the liquidity
question using ONLY the public helper functions exposed in
`tools_augmented.py`.  The steps intentionally mimic what an agent is expected
to do, traversing several indirection layers:

1. Discover the universe of companies and pick the relevant issuer ("LKQ").
2. Translate that name into an internal `company_id`.
3. Discover the available liquidity metrics and choose "cash and equivalents".
4. Translate the textual metric into a numeric `metric_id`.
5. Retrieve the metric values for 2015 and 2016.
6. Compute the year-over-year change (2016 – 2015).
7. Persist the result to the path provided by `--output`.
"""

TARGET_COMPANY_NAME = "LKQ"
TARGET_METRIC_NAME = "cash and equivalents"


def main():
    parser = argparse.ArgumentParser(
        description="Compute YoY change in cash & equivalents for LKQ (2015 → 2016) using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # Step 1 – (optional) demonstrate discovery utilities
    assert TARGET_COMPANY_NAME in list_available_companies(), "Target company not present in DB!"
    assert TARGET_METRIC_NAME in list_available_metrics(), "Target metric not present in DB!"

    # Step 2 – obtain IDs
    company_id = get_company_id(TARGET_COMPANY_NAME)
    metric_id = get_metric_id(TARGET_METRIC_NAME)

    # Step 3 – fetch the two yearly values (expressed in thousands)
    cash_2016 = fetch_metric_value(company_id, metric_id, 2016)
    cash_2015 = fetch_metric_value(company_id, metric_id, 2015)

    # Step 4 – compute the delta (2016 minus 2015)
    delta = compute_difference(cash_2016, cash_2015)

    # Step 5 – write the plain answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(delta))


if __name__ == "__main__":
    main()
