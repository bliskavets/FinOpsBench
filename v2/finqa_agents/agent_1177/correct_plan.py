import argparse
from tools import (
    get_other_earnings_amount,
    get_stock_based_comp_cost,
    compare_amounts_is_first_greater,
)


def main():
    parser = argparse.ArgumentParser(
        description="Determine if interest income exceeded stock-based compensation cost in 2010 by using the available tools"
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Retrieve the 2010 interest income from the Other Earnings breakdown
    # ---------------------------------------------------------------------
    interest_income_2010 = get_other_earnings_amount(2010, "interest income")

    # ---------------------------------------------------------------------
    # 2. Retrieve the 2010 stock-based compensation cost
    # ---------------------------------------------------------------------
    stock_comp_cost_2010 = get_stock_based_comp_cost(2010)

    # ---------------------------------------------------------------------
    # 3. Compare the two amounts using the helper comparison tool
    # ---------------------------------------------------------------------
    interest_greater_than_comp = compare_amounts_is_first_greater(
        interest_income_2010, stock_comp_cost_2010
    )

    # ---------------------------------------------------------------------
    # 4. Formulate the yes/no answer according to the question wording
    # ---------------------------------------------------------------------
    answer = "yes" if interest_greater_than_comp else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
