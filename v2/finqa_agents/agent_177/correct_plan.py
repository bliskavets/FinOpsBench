import argparse

from tools import (
    get_average_federal_funds_rate,
    calculate_rate_difference,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # --- Step-1: gather the necessary raw facts via tools ---
    rate_2009 = get_average_federal_funds_rate(2009)
    rate_2008 = get_average_federal_funds_rate(2008)

    # --- Step-2: reason over those facts to reach the solution ---
    change_pp = calculate_rate_difference(rate_2009, rate_2008)

    # The expected reporting format is one decimal place, e.g. "-1.8"
    answer = f"{change_pp:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()