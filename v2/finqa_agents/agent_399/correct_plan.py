import argparse
from tools import get_dividend_amount, calculate_percentage_growth


def format_percentage(value: float) -> str:
    """Format a float as a percentage string with one decimal place.
    Example: 26.7857 -> "26.8%"""
    return f"{value:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # Step-1: Obtain raw dividend figures for the two years of interest
    div_2009 = get_dividend_amount(2009)
    div_2010 = get_dividend_amount(2010)

    # Step-2: Compute percentage growth from 2009 → 2010
    growth_pct = calculate_percentage_growth(div_2009, div_2010)

    # Step-3: Convert to human-readable percentage string
    answer = format_percentage(growth_pct)

    # Persist the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
