import argparse

# Import augmented tools
from tools_augmented import (
    get_metric_value_by_name,
    calculate_difference,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the YoY increase in gross-margin percentage (2012 vs 2011) using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    COMPANY_NAME = "TargetCorp"
    METRIC_NAME = "Gross Margin Percentage"

    # Step 1 – fetch the two required metric values through the higher-level helper.
    gm_2012 = get_metric_value_by_name(COMPANY_NAME, 2012, METRIC_NAME)
    gm_2011 = get_metric_value_by_name(COMPANY_NAME, 2011, METRIC_NAME)

    # Step 2 – compute the year-over-year change using the dedicated arithmetic tool.
    increase = calculate_difference(gm_2012, gm_2011)

    # Step 3 – persist the answer for downstream evaluation.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(increase))


if __name__ == "__main__":
    main()
