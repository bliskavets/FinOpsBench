import argparse

from tools import (
    get_amount_for_item_year,
    sum_two_values,
    calculate_percentage,
)


def main(output_path: str):
    """Derive the required percentage using only the exposed tools."""

    # 1) Fetch 2010 amounts for the two components and the overall total
    cash_performance_bonds = get_amount_for_item_year("cash performance bonds", 2010)
    cash_guaranty_fund = get_amount_for_item_year("cash guaranty fund contributions", 2010)
    total_2010 = get_amount_for_item_year("total", 2010)

    # 2) Combine the two components to obtain the numerator
    numerator = sum_two_values(cash_performance_bonds, cash_guaranty_fund)

    # 3) Compute the percentage that the numerator represents of the total
    answer = calculate_percentage(numerator, total_2010, decimals=1)

    # 4) Persist the answer so it can be compared against the agent output
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()
    main(args.output)
