import argparse

from tools_augmented import (
    get_amount_for_item_year,
    add_two_numbers,
    get_total_cash_collateral,
    calculate_percentage,
)

def main(output_path: str):
    """Derive the requested percentage using only the augmented tools.

    Steps:
        1. Retrieve 2010 amounts for the two relevant collateral components.
        2. Add the two values to obtain the numerator.
        3. Retrieve the pre-computed total cash-collateral amount for 2010.
        4. Calculate the percentage and persist the answer.
    """

    # Step 1 – fetch individual component amounts (in millions)
    cash_performance_bonds = get_amount_for_item_year("cash performance bonds", 2010)
    cash_guaranty_fund = get_amount_for_item_year("cash guaranty fund contributions", 2010)

    # Step 2 – compute numerator via the dedicated addition tool
    numerator = add_two_numbers(cash_performance_bonds, cash_guaranty_fund)

    # Step 3 – denominator: total of all cash-collateral components for 2010
    total_cash_collateral = get_total_cash_collateral(2010)

    # Step 4 – percentage with one decimal place
    answer = calculate_percentage(numerator, total_cash_collateral, decimals=1)

    # Write the answer so test harness can compare it against agent output
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()
    main(args.output)
