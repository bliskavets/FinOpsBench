import argparse
from tools import get_income_tax_expense, get_net_income, get_pre_tax_income, calculate_ratio


def main():
    parser = argparse.ArgumentParser(description="Derive the 2013 effective tax rate using provided tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # Step-1: Gather the two primary figures for 2013
    year = 2013
    net_income_2013 = get_net_income(year)              # in millions
    tax_expense_2013 = get_income_tax_expense(year)     # in millions

    # Step-2: Compute pre-tax income using dedicated helper to keep the logic clear
    pre_tax_income_2013 = get_pre_tax_income(year)      # net + tax

    # Step-3: Calculate the effective tax rate (tax / pre-tax). Use percent flag.
    effective_rate = calculate_ratio(tax_expense_2013, pre_tax_income_2013, percent=True)

    # Step-4: Format to one decimal place followed by "%" as in the expected answer.
    answer = f"{effective_rate:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()