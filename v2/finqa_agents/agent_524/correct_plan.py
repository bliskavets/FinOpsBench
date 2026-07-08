import argparse
from tools import (
    get_total_berths_at_year,
    get_additional_berths_for_period,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: Fetch historical baseline (end-2013 global berths)
    baseline_berths = get_total_berths_at_year(2013)

    # Step-2: Fetch expected capacity additions for 2014-2018
    added_berths = get_additional_berths_for_period(2014, 2018)

    # Step-3: Compute percentage increase (one-decimal precision)
    pct_increase = round(added_berths / baseline_berths * 100, 1)
    answer = f"{pct_increase}%"  # formatted as required

    # Output the result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
