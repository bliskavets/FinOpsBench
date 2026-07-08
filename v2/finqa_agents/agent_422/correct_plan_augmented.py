import argparse
from pathlib import Path

from tools_augmented import (
    list_option_types_for_year,
    get_weighted_avg_price,
    compute_average,
)

# The target calendar years mentioned in the question
QUESTION_YEARS = [2006, 2005]


def fetch_exercisable_price(year: int) -> float:
    """Return the weighted-average exercise price for *exercisable* options.

    We first ask the DB which option_types are available for the given year
    (this is an extra hop that forces the user/agent to discover the correct
    option_type instead of assuming it), then pick "exercisable" explicitly.
    """
    option_types = list_option_types_for_year(year)
    if "exercisable" not in option_types:
        raise ValueError(
            f"Year {year} does not contain data for exercisable options; found: {option_types}"
        )
    return get_weighted_avg_price(year, option_type="exercisable")


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the average weighted-average exercise price for options "
            "outstanding (exercisable) in 2006 and 2005 using augmented tools."
        )
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    # Retrieve the weighted-average prices year by year (multi-hop via helper above)
    prices = [fetch_exercisable_price(yr) for yr in QUESTION_YEARS]

    # Compute arithmetic mean rounded to two decimals using the provided tool
    avg_price = compute_average(prices)

    answer = f"{avg_price:.2f}"

    # Persist answer
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
