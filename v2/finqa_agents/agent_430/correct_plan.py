import argparse
from tools import get_operating_income, get_income_tax_expense

def compute_net_income(year: int) -> int:
    """Compute net income (in millions) for a given year.

    Formula (simplified for this scenario):
        net income = operating income – income tax expense
    """
    operating_income = get_operating_income(year)
    income_tax_expense = get_income_tax_expense(year)
    return int(operating_income - income_tax_expense)


def main():
    parser = argparse.ArgumentParser(description="Compute net income for 2016 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_net_income(2016)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()