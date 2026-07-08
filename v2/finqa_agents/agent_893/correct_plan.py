import argparse

from tools import (
    get_class_a_balance,
    get_class_b_balance,
    calculate_percentage,
)


def main(output_path: str):
    """Compute the balance of Class A common stock as a percentage of
    Class B common stock for year-end 2017 and write it to *output_path*."""
    target_year = 2017

    # 1. Gather necessary figures via the abstraction tools.
    class_a_balance = get_class_a_balance(target_year)
    class_b_balance = get_class_b_balance(target_year)

    # 2. Transform the raw numbers into the requested metric.
    percentage_str = calculate_percentage(class_a_balance, class_b_balance, decimals=1)

    # 3. Deliver the answer.
    with open(output_path, "w") as f:
        f.write(percentage_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the Class A balance as a percentage of Class B balance."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)