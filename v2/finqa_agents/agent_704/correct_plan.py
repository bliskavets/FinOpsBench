import argparse
from pathlib import Path

# Import the tools defined for the synthetic environment
from tools import (
    fetch_option_count,
    fetch_exercise_price_for_year,
    multiply,
    convert_to_millions,
)


TARGET_OFFICER = "leo p . denault"
TARGET_YEAR = 2008


def main():
    parser = argparse.ArgumentParser(description="Compute total option value for Leo P. Denault (in millions).")
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    # 1. Retrieve option count for the officer in the target year.
    option_count = fetch_option_count(TARGET_OFFICER, TARGET_YEAR)
    if option_count is None:
        raise ValueError(f"No option grant record found for {TARGET_OFFICER} in {TARGET_YEAR}.")

    # 2. Retrieve the exercise price for the same year.
    exercise_price = fetch_exercise_price_for_year(TARGET_YEAR)
    if exercise_price is None:
        raise ValueError(f"Exercise price for year {TARGET_YEAR} not found in database.")

    # 3. Compute total dollar value.
    total_dollars = multiply(option_count, exercise_price)

    # 4. Convert to millions (rounded to one decimal place as per expected answer).
    total_millions = convert_to_millions(total_dollars, round_to=1)

    # 5. Write out the answer (as a plain string, no units).
    answer_str = str(total_millions)
    with open(Path(args.output), "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
