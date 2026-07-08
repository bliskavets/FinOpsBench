import argparse
from pathlib import Path

from tools import (
    list_years_with_option_data,
    get_option_metrics,
    calculate_average,
)


QUESTION_YEARS = {2005, 2006}


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average weighted-average exercise price for options outstanding in 2006 and 2005."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # Sanity-check that the required years are present in the DB
    available_years = set(list_years_with_option_data())
    missing = QUESTION_YEARS - available_years
    if missing:
        raise ValueError(f"Required year(s) {sorted(missing)} not found in database.")

    # Gather weighted-average prices for each target year
    prices = []
    for yr in sorted(QUESTION_YEARS):
        metrics = get_option_metrics(yr)
        prices.append(metrics["weighted_avg_price"])

    # Calculate the arithmetic mean rounded to two decimals (tool does the rounding)
    avg_price = calculate_average(prices)

    answer_str = f"{avg_price:.2f}"

    # Write answer
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()