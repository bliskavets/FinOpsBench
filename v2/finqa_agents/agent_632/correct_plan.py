import argparse

# Import only the tools we actually need. Doing the work in distinct hops keeps
# the reasoning path transparent and demonstrates how an agent should chain the
# tools together.
from tools import (
    get_option_fair_value,
    compute_percentage_decline,
)


def main():
    parser = argparse.ArgumentParser(
        description="Use the high-level tools to compute the percentage decline in the weighted-average estimated fair values of stock options granted from 2011 to 2012."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch the weighted-average fair values for the two years
    # ------------------------------------------------------------------
    value_2011 = get_option_fair_value(2011)
    value_2012 = get_option_fair_value(2012)

    # ------------------------------------------------------------------
    # 2. Compute the percentage decline between the two values
    # ------------------------------------------------------------------
    decline_str = compute_percentage_decline(value_2011, value_2012, decimals=1)

    # ------------------------------------------------------------------
    # 3. Persist the result for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(decline_str)


if __name__ == "__main__":
    main()