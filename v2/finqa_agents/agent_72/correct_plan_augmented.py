import argparse

from tools_augmented import (
    get_operating_profit,  # abstraction over the normalised DB
    compute_growth_rate,   # helper that transforms two numeric values into a % string
)

# Constants that define the question parameters
SEGMENT_CODE = "MST"            # Mission Systems & Training
TARGET_YEAR = 2012
COMPARISON_YEAR = 2011


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path where the answer string will be written"
    )
    args = parser.parse_args()

    # Step 1 – obtain the two operating-profit figures via the high-level tool.
    op_target_year = get_operating_profit(SEGMENT_CODE, TARGET_YEAR)
    op_comp_year = get_operating_profit(SEGMENT_CODE, COMPARISON_YEAR)

    # Step 2 – compute the YoY growth rate utilising the dedicated helper.
    growth_rate_str = compute_growth_rate(op_target_year, op_comp_year)

    # Step 3 – persist the answer so that the evaluation harness can read it.
    with open(args.output, "w") as f:
        f.write(growth_rate_str)


if __name__ == "__main__":
    main()
