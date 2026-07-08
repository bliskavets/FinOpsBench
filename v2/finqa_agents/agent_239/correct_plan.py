import argparse

from tools import (
    get_non_cash_items,
    get_cash_from_operations,
    calculate_percentage,
)


def main(output_path: str):
    """Compute: Non-cash items as a percentage of cash from operations (2018)."""

    # Step 1: Retrieve required financial metrics from the database via tools
    non_cash_2018 = get_non_cash_items(2018)  # numerator
    cash_ops_2018 = get_cash_from_operations(2018)  # denominator

    # Step 2: Convert to percentage string (rounded to the nearest whole percent)
    answer = calculate_percentage(non_cash_2018, cash_ops_2018)

    # Step 3: Persist the answer so that the evaluation harness can read it
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer string.")
    args = parser.parse_args()
    main(args.output)