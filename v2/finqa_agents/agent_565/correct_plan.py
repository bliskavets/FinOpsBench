import argparse
from tools import get_segment_sales_million, get_total_consumer_packaging_sales_million


def calculate_na_share_2015() -> str:
    """Compute the percentage share of North American Consumer Packaging sales in 2015."""
    year = 2015
    na_sales = get_segment_sales_million("North American Consumer Packaging", year)
    total_sales = get_total_consumer_packaging_sales_million(year)

    if total_sales == 0:
        raise ZeroDivisionError("Total sales for the year are zero – cannot compute percentage.")

    share_pct = round((na_sales / total_sales) * 100)  # round to nearest whole percent
    return f"{share_pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute correct answer for consumer packaging question.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    answer = calculate_na_share_2015()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()