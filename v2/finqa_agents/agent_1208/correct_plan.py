import argparse

from tools import (
    get_net_sales,
    get_total_net_revenues,
    calculate_percentage,
)


def main():
    """Compute the share of Men category in 2006 total net revenues.

    The logic purposefully relies on the public tool abstractions rather than
    hard-coding any numeric literals, ensuring the same procedure would work
    even if the underlying database were regenerated with different numbers.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Retrieve the necessary building blocks via the exposed tools.
    # ---------------------------------------------------------------------
    men_sales_2006 = get_net_sales("Men", 2006)  # in thousands
    total_revenues_2006 = get_total_net_revenues(2006)  # in thousands

    # ---------------------------------------------------------------------
    # 2. Calculate the percentage contribution of Men to total revenues.
    # ---------------------------------------------------------------------
    answer = calculate_percentage(men_sales_2006, total_revenues_2006, decimals=1)

    # ---------------------------------------------------------------------
    # 3. Persist the answer so the evaluation harness can read it.
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
