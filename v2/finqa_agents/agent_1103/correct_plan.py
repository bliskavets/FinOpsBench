import argparse
from tools import get_net_sales_for_year, get_operating_profit_for_year

def compute_operating_expenses(year: int) -> int:
    """Compute total operating expenses for the given year (in millions USD)."""
    net_sales = get_net_sales_for_year(year)
    operating_profit = get_operating_profit_for_year(year)
    # Operating expenses = Net sales - Operating profit
    return net_sales - operating_profit


def main():
    parser = argparse.ArgumentParser(description="Compute total operating expenses for 2009 using available tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    expenses_2009 = compute_operating_expenses(2009)

    # Write result to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(expenses_2009))


if __name__ == "__main__":
    main()
