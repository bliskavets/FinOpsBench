import argparse

# Import the high-level helper tools that hide the DB details.
from tools import (
    get_total_trading_days,
    get_gain_days_above_threshold,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that uses tools to compute the answer"
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Constants for this question
    company = "JPMorgan Chase & Co."
    year = 2012
    threshold_millions = 200  # dollars in millions, as specified in the question

    # --- Step 1: obtain individual pieces of information via tools ---
    total_days = get_total_trading_days(company, year)
    gain_days = get_gain_days_above_threshold(company, year, threshold_millions)

    # --- Step 2: combine them into the desired percentage string ---
    answer = calculate_percentage(gain_days, total_days, decimals=1)

    # --- Step 3: output the result ---
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()