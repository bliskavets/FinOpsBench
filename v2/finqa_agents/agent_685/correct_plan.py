import argparse

from tools import (
    get_2014_fixed_income_inflows,
    get_2014_liquidity_products_inflows,
    compare_numbers,
)


def main(output_path: str):
    """Compute whether 2014 fixed-income AUS net inflows tied to the Deutsche AWM
    stable-value acquisition exceeded liquidity-product inflows tied to the RBS AM
    money-market acquisition.  Write the answer ("yes" / "no") to *output_path*.
    """

    # 1. Retrieve individual inflow figures via the provided tools (first hop)
    fixed_income_inflows = get_2014_fixed_income_inflows()  # returns float billions
    liquidity_inflows = get_2014_liquidity_products_inflows()  # returns float billions

    # 2. Perform the comparison using the generic comparison tool (second hop)
    fixed_gt_liquidity = compare_numbers(fixed_income_inflows, liquidity_inflows, ">")

    # 3. Convert boolean result to the textual answer expected by evaluation logic
    answer = "yes" if fixed_gt_liquidity else "no"

    # 4. Persist answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()
    main(args.output)
