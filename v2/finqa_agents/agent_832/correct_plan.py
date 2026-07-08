import argparse

from tools import (
    get_initial_investment,
    get_cumulative_value,
    calculate_percentage_return,
)


COMPANY_NAME = "Edwards Lifesciences"
TARGET_YEAR = 2016

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Retrieve the baseline investment (always $100 per scenario description).
    initial_investment = get_initial_investment()

    # 2. Fetch the cumulative dollar value for the specified company at the target year.
    final_value = get_cumulative_value(COMPANY_NAME, TARGET_YEAR)

    # 3. Convert the dollar growth into a percentage cumulative return.
    pct_return = calculate_percentage_return(initial_investment, final_value)

    # 4. Format the answer exactly as required, e.g. "165%".
    answer = f"{int(pct_return)}%"

    # 5. Persist the answer for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
