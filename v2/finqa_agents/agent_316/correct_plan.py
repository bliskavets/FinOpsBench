import argparse
from tools import list_compensation_categories, get_compensation_amount


def compute_stock_option_percentage(year: int) -> str:
    """Return the percentage of total stock-based compensation represented
    by stock options for the specified *year* as a string like "18%"."""

    # Discover which compensation categories exist for the year (e.g. rsus, espp …)
    categories = list_compensation_categories(year)
    if not categories:
        raise ValueError(f"No compensation data available for year {year}")

    # Gather dollar amounts for all categories to obtain the denominator.
    total_amount = 0.0
    for cat in categories:
        total_amount += get_compensation_amount(year, cat)

    # Numerator: stock-option amount.
    stock_option_amount = get_compensation_amount(year, "stock_options")

    # Percentage rounded to nearest integer, formatted with a percent sign.
    pct = round(stock_option_amount / total_amount * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_stock_option_percentage(2018)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
