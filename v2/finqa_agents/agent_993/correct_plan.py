import argparse

from tools import (
    get_liability_end_of_year,
    compute_percentage_change,
    round_to_whole_percent,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage change in U.S. pharmaceutical sales return, "
            "rebate, and discount liability balances between 2017 and 2018."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # Step 1: Retrieve liability balances for the two years of interest.
    liability_2018 = get_liability_end_of_year(2018)
    liability_2017 = get_liability_end_of_year(2017)

    # Step 2: Calculate the year-over-year percentage change.
    pct_change = compute_percentage_change(liability_2018, liability_2017)

    # Step 3: Round to the nearest whole percent, as required in the answer format.
    pct_change_rounded = round_to_whole_percent(pct_change)

    # Step 4: Format the answer as a percentage string.
    answer = f"{pct_change_rounded}%"

    # Step 5: Persist the answer to the requested output path.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
